"""
Application configuration loaded from environment variables.
"""
import os
from dotenv import load_dotenv

load_dotenv()


class Config:
    MONGO_URI = os.getenv("MONGO_URI", "mongodb://localhost:27017/student_budget_investor")
    JWT_SECRET = os.getenv("JWT_SECRET", "change_this_secret")
    JWT_ALGORITHM = "HS256"
    JWT_EXPIRY_HOURS = int(os.getenv("JWT_EXPIRY_HOURS", "24"))

    STOCK_API_PROVIDER = os.getenv("STOCK_API_PROVIDER", "").strip().lower()
    STOCK_API_KEY = os.getenv("STOCK_API_KEY", "").strip()
    STOCK_API_BASE_URL = os.getenv("STOCK_API_BASE_URL", "").strip()

    ADMIN_NAME = os.getenv("ADMIN_NAME", "System Admin")
    ADMIN_EMAIL = os.getenv("ADMIN_EMAIL", "admin@example.com")
    ADMIN_PASSWORD = os.getenv("ADMIN_PASSWORD", "")

    FLASK_ENV = os.getenv("FLASK_ENV", "development")
    DEBUG = FLASK_ENV != "production"

    PORT = int(os.getenv("PORT", "5000"))

    # Demo mode is automatically enabled when no live market data provider is configured.
    DEMO_MODE_FORCED = os.getenv("FORCE_DEMO_MODE", "false").lower() == "true"

    @property
    def HAS_STOCK_PROVIDER(self):
        return bool(self.STOCK_API_PROVIDER and self.STOCK_API_KEY and self.STOCK_API_BASE_URL)


config = Config()
