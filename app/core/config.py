import os

from dotenv import load_dotenv

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")

if not DATABASE_URL:
    raise ValueError("DATABASE_URL is missing from the .env file.")

FREE_AI_API_KEY = os.getenv("FREE_AI_API_KEY")
FREE_AI_BASE_URL = "https://www.freeai.com/api/v1"
FREE_AI_MODEL = os.getenv("FREE_AI_MODEL", "auto")
