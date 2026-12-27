import os 
from datetime import timedelta
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parents[1]
ROOT_DIR = Path(__file__).resolve().parents[3]

load_dotenv(ROOT_DIR / ".env")

class Config: 
    SECRET_KEY = os.getenv("JWT_SECRET_KEY")
    JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY")
    JWT_ACCESS_TOKEN_EXPIRES = timedelta(hours= 8)

    SQLALCHEMY_DATABASE_URI = os.getenv(
        "AUTH_DATABASE_URL",
        f"sqlite:///{BASE_DIR / 'auth.db'}"
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    if not JWT_SECRET_KEY:
        raise RuntimeError("Falta JWT_SECRET_KEY en el archivo .env")