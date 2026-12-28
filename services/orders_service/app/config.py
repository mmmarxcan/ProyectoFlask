import os 
from pathlib import Path
from shared.config import BaseConfig

BASE_DIR = Path(__file__).resolve().parents[1]

class Config(BaseConfig):
    SQLALCHEMY_DATABASE_URI = os.getenv("ORDERS_DATABASE_URL",
        f"sqlite:///{BASE_DIR / 'orders.db'}",
    )