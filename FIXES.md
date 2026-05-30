# SmartNerve AI — Bug Fixes & Corrections

This document describes every file that was changed, what was wrong, and what was fixed.
Apply these files **on top of** your existing project by copying them into the same paths.

---

## Files Changed

| File | Issue | Fix |
|---|---|---|
| `backend/requirements.txt` | Flask vs FastAPI conflict; Python 3.14 incompatible; unused `pathfinding` package | Pinned Flask-only stack; set Python 3.10/3.11 compatible versions; removed `pathfinding` |
| `backend/app/main.py` | Routes duplicated `routers/` but routers used FastAPI `APIRouter` | Rewritten as clean Flask app; all routes use `@app.route` + `@jwt_required()` |
| `backend/app/routers/inference.py` | Imported `fastapi.APIRouter`, `fastapi.Depends`, `fastapi.UploadFile` — crashes on import | Rewritten as Flask `Blueprint`; uses `request.files`, `@jwt_required()` |
| `backend/app/routers/metrics.py` | Same FastAPI imports; referenced `db.scans` (wrong attribute — should be `db.db`) | Rewritten as Flask `Blueprint`; fixed DB collection access |
| `backend/app/dependencies.py` | Imported `fastapi.Security`, `fastapi.HTTPBearer` — incompatible with Flask | Replaced with `flask_jwt_extended.get_jwt()` + `get_jwt_identity()` helper |
| `backend/.env.example` | Missing `AUTH_PORT`, `GOOGLE_CLIENT_ID`; confusing comments | Added all fields with clear documentation |
| `scripts/e2e_test.py` | Tried to import FastAPI `TestClient`; wrong `scan_bytes` API for Flask test client | Rewrote using `app.test_client()` (Flask); fixed multipart upload syntax |
| `scripts/setup_envs.bat` | No Python version check; accepted Python 3.14 | Added version gate: requires 3.10 or 3.11 |
| `scripts/setup_envs.ps1` | Same — no version guard | Added version gate with warning for >3.11 |
| `scripts/run_all.bat` | `cd backend` before activating venv broke `python -m backend.app.main` imports | Now stays at project root; uses `python -m backend.app.main` |
| `scripts/run_all.ps1` | Same path issue | Fixed to run from project root |
| `backend/__init__.py` | Missing — broke `from backend.app.X import Y` across the codebase | Created |
| `backend/app/__init__.py` | Missing | Created |
| `backend/app/routers/__init__.py` | Missing | Created |
| `backend/app/services/__init__.py` | Missing | Created |
| `models/__init__.py` | Missing | Created |
| `inference/__init__.py` | Missing | Created |
| `datasets/__init__.py` | Missing | Created |
| `training/__init__.py` | Missing | Created |

---

## Files NOT Changed (correct as-is)

- `backend/app/auth_service.py` — correct Flask app on port 5000 ✅
- `backend/app/config.py` — correct settings loader ✅
- `backend/app/database.py` — correct MongoDB manager ✅
- `backend/app/services/pipeline.py` — correct end-to-end pipeline ✅
- `models/transunet.py` — correct TransUNet implementation ✅
- `models/unet.py` — correct ✅
- `models/attention_unet.py` — correct ✅
- `inference/confidence.py` — correct MC Dropout + TTA ✅
- `inference/path_planning.py` — correct A* planner ✅
- `inference/risk_map.py` — correct heuristic vessel detection ✅
- `inference/refine.py` — correct mask post-processing ✅
- `inference/visualization.py` — correct base64 visualizers ✅
- `inference/explainability.py` — correct Grad-CAM ✅
- `datasets/preprocess.py` — correct CLAHE pipeline ✅
- `datasets/dataset.py` — correct DataLoader ✅
- `training/train.py` — correct training loop ✅
- `training/evaluate.py` — correct evaluation pipeline ✅
- `frontend/` — all React/Vite components correct ✅

---

## How to Apply

1. **Copy all fixed files** into your project at the same paths shown above.
2. **Delete your old venv** and recreate it with Python 3.10 or 3.11:
   ```cmd
   rmdir /s /q backend\venv
   python -m venv backend\venv
   ```
3. **Run setup**:
   ```cmd
   scripts\setup_envs.bat
   ```
4. **Verify** with E2E test:
   ```cmd
   backend\venv\Scripts\python scripts\e2e_test.py
   ```
5. **Launch** all services:
   ```cmd
   scripts\run_all.bat
   ```

---

## Root Cause Summary

The project was started with FastAPI (routers, dependencies) and then partially migrated
to Flask (main.py, auth_service.py), leaving both frameworks co-existing in the same
service. Since FastAPI and Flask are fundamentally incompatible (different request objects,
different routing, different dependency injection), any import of the router files caused
an immediate crash.

The fix commits fully to Flask — the framework already used by main.py and auth_service.py —
by rewriting the two router files as Flask Blueprints and replacing the FastAPI-specific
`dependencies.py` with a Flask-JWT-Extended equivalent.

No AI pipeline code was changed. The segmentation models, confidence estimator, A* planner,
risk map generator, and all visualization code were correct and are untouched.
