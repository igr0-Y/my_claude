import os
from dotenv import load_dotenv

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")
API_KEY = os.getenv("API_KEY")
BASE_URL = os.getenv("BASE_URL")
MODEL_CHAT = os.getenv("MODEL_CHAT")
MODEL_CODE = os.getenv("MODEL_CODE")
