import os
from pathlib import Path

from dotenv import load_dotenv

# Explicit path so the .env file is found regardless of the process's
# working directory (some hosts run the app from a different cwd).
load_dotenv(Path(__file__).resolve().parent.parent / ".env")


def _require(name: str) -> str:
    value = os.getenv(name)
    if not value:
        raise RuntimeError(
            f"Missing required environment variable: {name}. "
            f"Set it in your .env file (see .env.example) or in your host's environment settings."
        )
    return value


SECRET_KEY = _require("SECRET_KEY")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "30"))

DATABASE_URL = _require("DATABASE_URL")

CORS_ORIGINS = [
    origin.strip()
    for origin in os.getenv("CORS_ORIGINS", "").split(",")
    if origin.strip()
]

# Used only to seed the first admin account when the users table is empty.
# Leave unset after the first successful boot.
ADMIN_SEED_USERNAME = os.getenv("ADMIN_SEED_USERNAME")
ADMIN_SEED_PASSWORD = os.getenv("ADMIN_SEED_PASSWORD")
ADMIN_SEED_NAME = os.getenv("ADMIN_SEED_NAME", "Admin")

RATE_LIMIT_LOGIN = os.getenv("RATE_LIMIT_LOGIN", "5/minute")
