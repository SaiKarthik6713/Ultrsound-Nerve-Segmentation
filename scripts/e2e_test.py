"""
scripts/e2e_test.py
====================
End-to-end integration test for the SmartNerve AI Flask backend.

Run from the PROJECT ROOT with the venv active:
    backend\\venv\\Scripts\\python scripts/e2e_test.py

What this tests:
  1. /api/health                    — service liveness
  2. /api/inference/upload          — full AI pipeline (upload → results)
  3. /api/metrics/benchmark         — model comparison table
  4. /api/metrics/history           — per-user scan log
  5. /api/diagnostics/report        — dataset health report
  6. /api/config/confidence GET     — read confidence weights
  7. /api/config/confidence POST    — update confidence weights
"""

import os
import sys
import json
import numpy as np
import logging

# ---------------------------------------------------------------------------
# Ensure project root is on the path
# ---------------------------------------------------------------------------
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

logging.basicConfig(level=logging.WARNING)  # Suppress verbose library logs during test

from backend.app.main import app

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _make_token(flask_app) -> str:
    """Mints a valid JWT token using Flask-JWT-Extended inside app context."""
    with flask_app.app_context():
        from flask_jwt_extended import create_access_token
        return create_access_token(
            identity="test_user_001",
            additional_claims={
                "email": "clinical.tester@smartnerve.org",
                "name":  "Dr. Alex Tester",
                "role":  "Clinician",
                "id":    "test_user_001"
            }
        )


def _make_dummy_image() -> bytes:
    """Returns a 256×256 grayscale PNG as bytes (simulates ultrasound scan)."""
    from PIL import Image
    import io
    rng = np.random.default_rng(42)
    arr = rng.integers(30, 200, (256, 256), dtype=np.uint8)
    buf = io.BytesIO()
    Image.fromarray(arr, mode="L").save(buf, format="PNG")
    buf.seek(0)
    return buf.read()


# ---------------------------------------------------------------------------
# Test runner
# ---------------------------------------------------------------------------

def run_integration_test():
    print("=" * 65)
    print("  SmartNerve AI — Flask Backend Integration & E2E Test")
    print("=" * 65)

    app.config["TESTING"] = True
    client = app.test_client()

    token  = _make_token(app)
    auth   = {"Authorization": f"Bearer {token}"}
    passed = 0
    failed = 0

    # ------------------------------------------------------------------
    # 1. Health check
    # ------------------------------------------------------------------
    print("\n[1/7] GET /api/health")
    resp = client.get("/api/health")
    data = resp.get_json()
    assert resp.status_code == 200, f"FAIL — {resp.status_code}: {data}"
    print(f"      status={resp.status_code}  payload={data}")
    passed += 1

    # ------------------------------------------------------------------
    # 2. Inference upload (full pipeline)
    # ------------------------------------------------------------------
    print("\n[2/7] POST /api/inference/upload  (model_type=transunet)")

    # Look for a real .tif first; fall back to synthetic PNG
    train_dir = os.path.join(PROJECT_ROOT, "train")
    scan_bytes = None
    scan_name  = "dummy_scan.png"

    if os.path.isdir(train_dir):
        tifs = [f for f in os.listdir(train_dir)
                if f.endswith(".tif") and not f.endswith("_mask.tif")]
        if tifs:
            scan_name  = tifs[0]
            scan_path  = os.path.join(train_dir, scan_name)
            with open(scan_path, "rb") as fh:
                scan_bytes = fh.read()
            print(f"      Using real dataset file: {scan_name}")

    if scan_bytes is None:
        scan_bytes = _make_dummy_image()
        print("      No dataset found — using synthetic 256×256 grayscale PNG")

    resp = client.post(
        "/api/inference/upload?model_type=transunet",
        data={"file": (__import__("io").BytesIO(scan_bytes), scan_name)},
        headers=auth,
        content_type="multipart/form-data"
    )
    data = resp.get_json()
    assert resp.status_code == 200, f"FAIL — {resp.status_code}: {data}"

    print(f"      model_type       : {data.get('model_type')}")
    print(f"      has_nerve        : {data.get('has_nerve')}")
    print(f"      confidence       : {data.get('confidence', 0):.4f}  ({data.get('category')})")
    print(f"      path_status      : {data.get('path_status')}")
    print(f"      insertion_angle  : {data.get('insertion_angle', 0):.2f}°")
    print(f"      path_distance    : {data.get('path_distance', 0):.2f} px")
    print(f"      is_untrustworthy : {data.get('is_untrustworthy')}")

    vis = data.get("visualizations", {})
    for key in ("original", "overlay", "explainability", "uncertainty", "path", "risk_heatmap"):
        assert key in vis, f"FAIL — missing visualization key: {key}"
    print("      All 6 visualization layers present ✓")
    passed += 1

    # ------------------------------------------------------------------
    # 3. Model benchmarks
    # ------------------------------------------------------------------
    print("\n[3/7] GET /api/metrics/benchmark")
    resp = client.get("/api/metrics/benchmark", headers=auth)
    data = resp.get_json()
    assert resp.status_code == 200, f"FAIL — {resp.status_code}: {data}"
    assert len(data) >= 3, "FAIL — expected at least 3 model entries"
    models = [row["Model"] for row in data]
    print(f"      Models returned: {models}")
    passed += 1

    # ------------------------------------------------------------------
    # 4. Scan history
    # ------------------------------------------------------------------
    print("\n[4/7] GET /api/metrics/history")
    resp = client.get("/api/metrics/history", headers=auth)
    data = resp.get_json()
    assert resp.status_code == 200, f"FAIL — {resp.status_code}: {data}"
    print(f"      Records returned: {len(data)}")
    passed += 1

    # ------------------------------------------------------------------
    # 5. Dataset diagnostics
    # ------------------------------------------------------------------
    print("\n[5/7] GET /api/diagnostics/report")
    resp = client.get("/api/diagnostics/report", headers=auth)
    data = resp.get_json()
    assert resp.status_code == 200, f"FAIL — {resp.status_code}: {data}"
    print(f"      Dataset status: {data.get('status', 'N/A')}")
    passed += 1

    # ------------------------------------------------------------------
    # 6. Confidence config — GET
    # ------------------------------------------------------------------
    print("\n[6/7] GET /api/config/confidence")
    resp = client.get("/api/config/confidence", headers=auth)
    data = resp.get_json()
    assert resp.status_code == 200, f"FAIL — {resp.status_code}: {data}"
    print(f"      Current weights: w1={data['w1']}  w2={data['w2']}  w3={data['w3']}")
    passed += 1

    # ------------------------------------------------------------------
    # 7. Confidence config — POST update
    # ------------------------------------------------------------------
    print("\n[7/7] POST /api/config/confidence")
    resp = client.post(
        "/api/config/confidence",
        json={"w1": 0.5, "w2": 0.25, "w3": 0.25},
        headers=auth
    )
    data = resp.get_json()
    assert resp.status_code == 200, f"FAIL — {resp.status_code}: {data}"
    assert data["w1"] == 0.5,  "FAIL — w1 not updated"
    assert data["w2"] == 0.25, "FAIL — w2 not updated"
    assert data["w3"] == 0.25, "FAIL — w3 not updated"
    print(f"      Updated weights: w1={data['w1']}  w2={data['w2']}  w3={data['w3']}")
    passed += 1

    # ------------------------------------------------------------------
    # Summary
    # ------------------------------------------------------------------
    print("\n" + "=" * 65)
    print(f"  RESULTS: {passed} passed / {failed} failed")
    if failed == 0:
        print("  ✅  ALL TESTS PASSED — Pipeline fully verified.")
    else:
        print("  ❌  SOME TESTS FAILED — review output above.")
    print("=" * 65)


if __name__ == "__main__":
    run_integration_test()

