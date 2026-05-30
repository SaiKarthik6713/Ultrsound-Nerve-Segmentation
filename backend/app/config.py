import os
from dotenv import load_dotenv

load_dotenv()

class Settings:
    """
    Loads application configurations from environment variables or .env file.
    """
    PORT: int = int(os.getenv("PORT", 8000))
    HOST: str = os.getenv("HOST", "127.0.0.1")
    
    # MongoDB Settings
    MONGO_URI: str = os.getenv("MONGO_URI", "mongodb://localhost:27017/nerve_db")
    
    # Security Settings (Shared secret between services)
    JWT_SECRET_KEY: str = os.getenv("JWT_SECRET", "super_secret_jwt_signing_key_change_me_in_production")
    JWT_SECRET: str = os.getenv("JWT_SECRET", "super_secret_jwt_signing_key_change_me_in_production")
    JWT_ALGORITHM: str = "HS256"
    
    # AI Model Settings
    MODEL_WEIGHTS_PATH: str = "./models/checkpoints/transunet_best.pth"
    DEVICE: str = "cuda"

settings = Settings()
