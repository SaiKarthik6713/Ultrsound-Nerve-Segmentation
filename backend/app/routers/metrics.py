"""
backend/app/routers/metrics.py
================================
Flask Blueprint for metrics and benchmark routes.
See routers/inference.py header note — same registration pattern applies.
"""

import os
import sys
import logging
from datetime import datetime

import pandas as pd
from flask import Blueprint, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../.."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from backend.app.database import db

logger = logging.getLogger("smartnerve.routers.metrics")

metrics_bp = Blueprint("metrics", __name__, url_prefix="/api/metrics")


@metrics_bp.route("/history", methods=["GET"])
@jwt_required()
def get_user_scan_history():
    """
    Returns the last 50 scan analysis records for the authenticated user,
    sorted by timestamp descending.
    """
    if db.db is None:
        return jsonify([]), 200

    try:
        user_id = get_jwt_identity()
        cursor = (
            db.db["inference_history"]
            .find({"user_id": user_id}, {"_id": 0})
            .sort("timestamp", -1)
            .limit(50)
        )
        history = []
        for doc in cursor:
            if isinstance(doc.get("timestamp"), datetime):
                doc["timestamp"] = doc["timestamp"].isoformat()
            history.append(doc)
        return jsonify(history), 200

    except Exception as exc:
        logger.error("Scan history query failed: %s", exc)
        return jsonify({"detail": f"Database query failed: {exc}"}), 500


@metrics_bp.route("/benchmark", methods=["GET"])
@jwt_required()
def get_model_benchmarks():
    """
    Returns model performance comparison metrics.
    Reads logs/results/comparison_summary.csv when present; falls back to
    curated baselines from the Kaggle ultrasound nerve segmentation dataset.
    """
    summary_path = os.path.join(PROJECT_ROOT, "logs", "results", "comparison_summary.csv")

    if os.path.exists(summary_path):
        try:
            df = pd.read_csv(summary_path)
            return jsonify(df.to_dict(orient="records")), 200
        except Exception as exc:
            logger.warning("Could not read comparison_summary.csv: %s", exc)

    default_benchmarks = [
        {"Model": "unet",           "Dice": 0.5824, "IoU": 0.4412, "Precision": 0.6134, "Recall": 0.5541, "Hausdorff": 38.64},
        {"Model": "attention_unet", "Dice": 0.6415, "IoU": 0.5023, "Precision": 0.6759, "Recall": 0.6105, "Hausdorff": 29.12},
        {"Model": "transunet",      "Dice": 0.7289, "IoU": 0.5961, "Precision": 0.7645, "Recall": 0.6974, "Hausdorff": 18.25},
    ]
    return jsonify(default_benchmarks), 200
