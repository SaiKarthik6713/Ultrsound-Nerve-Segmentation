import os
import sys
import datetime
import requests
from flask import Flask, request, jsonify
from flask_jwt_extended import JWTManager, create_access_token, jwt_required, get_jwt_identity
from flask_cors import CORS
from bson import ObjectId

# Add parent directory to path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '../..')))

from backend.app.config import settings
from backend.app.database import db

app = Flask(__name__)
app.config["JWT_SECRET_KEY"] = settings.JWT_SECRET
jwt = JWTManager(app)

# Allow CORS requests from Vite frontend (port 5173)
CORS(app, resources={r"/api/*": {"origins": "http://localhost:5173"}})

@app.route("/api/auth/google", methods=["POST"])
def google_login():
    """
    Validates Google ID token or runs in Development Mock Mode.
    Returns signed JWT access token and user profile details.
    """
    data = request.get_json() or {}
    id_token = data.get("idToken")
    
    if not id_token:
        return jsonify({"message": "ID Token is required"}), 400
        
    email = None
    name = None
    google_id = None
    
    # 1. Check for Mock / Dev Mode
    if id_token.startswith("mock_"):
        # Simulated profile for local offline demo
        email = "dr.sarah.jenkins@smartnerve.org"
        name = "Dr. Sarah Jenkins"
        google_id = "mock_google_id_12345678"
    else:
        # 2. Google OAuth 2.0 Secure Token Verification
        try:
            google_url = f"https://oauth2.googleapis.com/tokeninfo?id_token={id_token}"
            response = requests.get(google_url, timeout=5)
            if response.status_code != 200:
                return jsonify({"message": "Invalid Google Token verification response from Google API"}), 401
                
            payload = response.json()
            email = payload.get("email")
            name = payload.get("name", email.split("@")[0] if email else "User")
            google_id = payload.get("sub")
            
            if not email:
                return jsonify({"message": "Google Token lacks email identifier"}), 401
        except Exception as e:
            return jsonify({"message": f"OAuth Verification failed: {str(e)}"}), 500
            
    # 3. Synchronize with MongoDB users collection
    if db.db is None:
        # Fallback if DB is disconnected
        mock_user_id = "000000000000000000000000"
        access_token = create_access_token(
            identity=mock_user_id,
            additional_claims={"email": email, "name": name, "role": "Clinician", "id": mock_user_id}
        )
        return jsonify({
            "token": access_token,
            "user": {
                "id": mock_user_id,
                "email": email,
                "name": name,
                "role": "Clinician",
                "createdAt": datetime.datetime.utcnow().isoformat()
            }
        }), 200
        
    try:
        users_col = db.db["users"]
        existing_user = users_col.find_one({"email": email})
        
        if existing_user:
            user_id = str(existing_user["_id"])
            role = existing_user.get("role", "Clinician")
            created_at = existing_user.get("createdAt", datetime.datetime.utcnow()).isoformat()
        else:
            # Create user profile
            new_user = {
                "email": email,
                "name": name,
                "googleId": google_id,
                "role": "Clinician",
                "createdAt": datetime.datetime.utcnow()
            }
            res = users_col.insert_one(new_user)
            user_id = str(res.inserted_id)
            role = "Clinician"
            created_at = new_user["createdAt"].isoformat()
            
        # 4. Generate JWT access token with claims
        access_token = create_access_token(
            identity=user_id,
            additional_claims={"email": email, "name": name, "role": role, "id": user_id}
        )
        
        return jsonify({
            "token": access_token,
            "user": {
                "id": user_id,
                "email": email,
                "name": name,
                "role": role,
                "createdAt": created_at
            }
        }), 200
    except Exception as e:
        return jsonify({"message": f"Database user sync failed: {str(e)}"}), 500

@app.route("/api/auth/me", methods=["GET"])
@jwt_required()
def get_me():
    """
    Returns the authenticated user's profile details.
    """
    user_id = get_jwt_identity()
    if db.db is None:
        return jsonify({"id": user_id, "email": "offline@smartnerve.org", "name": "Offline User", "role": "Clinician"}), 200
        
    try:
        user = db.db["users"].find_one({"_id": ObjectId(user_id)})
        if not user:
            return jsonify({"message": "User not found"}), 404
            
        return jsonify({
            "id": str(user["_id"]),
            "email": user["email"],
            "name": user["name"],
            "role": user.get("role", "Clinician"),
            "createdAt": user.get("createdAt", datetime.datetime.utcnow()).isoformat()
        }), 200
    except Exception as e:
        return jsonify({"message": f"Database search failed: {str(e)}"}), 500

if __name__ == "__main__":
    db.connect()
    # Run auth app on port 5000
    app.run(host="127.0.0.1", port=5000, debug=True)
