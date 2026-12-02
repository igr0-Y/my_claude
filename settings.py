import os
from dotenv import load_dotenv

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")
API_KEY = os.getenv("API_KEY")
BASE_URL = os.getenv("BASE_URL")
SECRET_KEY = os.getenv("SECRET_KEY")

AVAILABLE_MODELS = {
    key.replace("MODEL_", "").lower(): val
    for key, val in os.environ.items()
    if key.startswith("MODEL_") and val
}

DEFAULT_MODEL = os.getenv("DEFAULT_MODEL", "haiku").lower()
