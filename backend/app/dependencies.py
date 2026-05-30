"""
backend/app/dependencies.py
=============================
Shared authentication helper for Flask routes.

Usage in any Flask route:
    from backend.app.dependencies import require_user

    @app.route("/api/some/protected")
    @jwt_required()
    def protected_route():
        user = require_user()   # Returns dict with id, email, name
        ...

This replaces the FastAPI Depends(get_current_user) pattern with a simple
function call after @jwt_required() has already validated the token.
"""

import sys
import os
import logging

from flask import jsonify
from flask_jwt_extended import get_jwt, get_jwt_identity

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "../.."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

logger = logging.getLogger("smartnerve.dependencies")


def require_user() -> dict:
    """
    Extracts the authenticated user payload from the current JWT context.

    Must be called inside a route decorated with @jwt_required().

    Returns:
        dict: {
            "id":    str  — MongoDB user ID or mock ID,
            "email": str  — user email address,
            "name":  str  — display name (empty string if not present)
        }

    Raises:
        Does NOT raise — flask_jwt_extended's @jwt_required() handles
        invalid/missing tokens before this function is reached.
    """
    user_id = get_jwt_identity()          # The 'sub' (identity) field
    claims  = get_jwt()                   # All additional claims

    email = claims.get("email", "")
    name  = claims.get("name", "")

    # Prefer explicit 'id' claim over 'sub' to match token minting in auth_service.py
    resolved_id = claims.get("id") or user_id

    return {
        "id":    resolved_id,
        "email": email,
        "name":  name,
    }
