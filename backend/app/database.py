from pymongo import MongoClient
import logging
from backend.app.config import settings

logger = logging.getLogger("backend")

class Database:
    """
    Manages MongoDB connections and collections for scan analysis logs.
    """
    def __init__(self):
        self.client = None
        self.db = None
        
    def connect(self):
        try:
            self.client = MongoClient(settings.MONGO_URI, serverSelectionTimeoutMS=5000)
            self.db = self.client.get_database()
            # Run quick ping to verify connection
            self.client.admin.command('ping')
            logger.info("Successfully connected to MongoDB!")
        except Exception as e:
            logger.error(f"Failed to connect to MongoDB: {e}")
            self.client = None
            self.db = None

    def close(self):
        if self.client:
            self.client.close()
            logger.info("MongoDB connection closed.")

db = Database()
db.connect()
