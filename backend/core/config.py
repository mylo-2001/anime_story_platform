import os
from dotenv import load_dotenv

# Instance path: backend/instance/database.db
_BACKEND_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# Φόρτωση .env από backend/
load_dotenv(os.path.join(_BACKEND_DIR, ".env"))
_INSTANCE_PATH = os.path.join(_BACKEND_DIR, "instance", "database.db")


class Config:
    SECRET_KEY = os.getenv("SECRET_KEY")
    if not SECRET_KEY:
        raise ValueError(
            "SECRET_KEY environment variable is required. Set it in .env file."
        )
    GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
    SQLALCHEMY_DATABASE_URI = f"sqlite:///{_INSTANCE_PATH}"
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    WTF_CSRF_ENABLED = True
    PERMANENT_SESSION_LIFETIME = 86400  # 24 hours
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
