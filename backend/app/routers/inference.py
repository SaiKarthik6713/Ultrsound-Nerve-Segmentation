"""
backend/app/routers/inference.py
=================================
Flask Blueprint for ultrasound inference routes.
NOTE: These routes are registered on the main Flask app via app.register_blueprint().
      They are kept here as a separate module for code organisation but are NOT
      a separate FastAPI router — the project uses Flask throughout.

All routes in this Blueprint are also defined directly in main.py for simplicity
during single-service deployment. This file is preserved as the canonical
route definition and can be activated in main.py with:

    from backend.app.routers.inference import inference_bp
    app.register_blueprint(inference_bp)
"""

import os
import sys
import uuid
import logging

from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../.."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from backend.app.services.pipeline import pipeline_manager

logger = logging.getLogger("smartnerve.routers.inference")

inference_bp = Blueprint("inference", __name__, url_prefix="/api/inference")

TEMP_UPLOAD_DIR = os.path.join(PROJECT_ROOT, "backend", "temp_uploads")
os.makedirs(TEMP_UPLOAD_DIR, exist_ok=True)


@inference_bp.route("/upload", methods=["POST"])
@jwt_required()
def upload_ultrasound_scan():
    """
    Accepts an ultrasound image via multipart/form-data (field: 'file').
    Runs preprocessing → segmentation → confidence estimation →
    risk mapping → A* path planning → visualization.

    Query params:
        model_type (str): unet | attention_unet | transunet | best
    Returns:
        JSON with visualizations (base64), confidence scores, path stats.
    """
    if "file" not in request.files:
        return jsonify({"detail": "No file part. Use multipart/form-data with field 'file'."}), 400

    file = request.files["file"]
    if file.filename == "":
        return jsonify({"detail": "No file selected."}), 400

    model_type = request.args.get("model_type", "transunet")
    if model_type not in ("unet", "attention_unet", "transunet", "best"):
        return jsonify({"detail": "Invalid model_type. Choose: unet | attention_unet | transunet | best"}), 400

    ext = os.path.splitext(file.filename)[1].lower()
    if ext not in (".tif", ".tiff", ".png", ".jpg", ".jpeg"):
        return jsonify({"detail": "Unsupported format. Upload .tif, .tiff, .png, .jpg, or .jpeg."}), 400

    temp_path = os.path.join(TEMP_UPLOAD_DIR, f"{uuid.uuid4()}{ext}")
    try:
        file.save(temp_path)
        user_id = get_jwt_identity()

        results = pipeline_manager.process_ultrasound(
            image_path=temp_path,
            user_id=user_id,
            model_type=model_type,
            explainability=True
        )
        return jsonify(results), 200

    except FileNotFoundError as exc:
        logger.error("Saved image not found: %s", exc)
        return jsonify({"detail": str(exc)}), 404

    except Exception as exc:
        logger.exception("Inference pipeline error")
        return jsonify({"detail": f"Pipeline failed: {exc}"}), 500

    finally:
        if os.path.exists(temp_path):
            os.remove(temp_path)
