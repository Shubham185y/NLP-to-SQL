import os

from dotenv import load_dotenv

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")

if not DATABASE_URL:
    raise ValueError("DATABASE_URL is missing from the .env file.")

OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "qwen2.5:3b")
