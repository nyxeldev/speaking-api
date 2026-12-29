import logging
from datetime import datetime, timedelta, timezone

import psycopg2
from jose import jwt
from passlib.context import CryptContext

from app.config import (
    ACCESS_TOKEN_EXPIRE_MINUTES,
    ADMIN_SEED_NAME,
    ADMIN_SEED_PASSWORD,
    ADMIN_SEED_USERNAME,
    ALGORITHM,
    SECRET_KEY,
)
from app.db import get_db

logger = logging.getLogger(__name__)

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def seed_admin_if_needed():
    """Create the first admin account only if the users table is empty.
    Never overwrites an existing account, so credential changes persist
    across restarts and deploys."""
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM users")
        if cursor.fetchone()[0] > 0:
            return
        if not ADMIN_SEED_USERNAME or not ADMIN_SEED_PASSWORD:
            logger.warning(
                "No admin account exists yet and ADMIN_SEED_USERNAME / "
                "ADMIN_SEED_PASSWORD are not set. Set both environment "
                "variables once to create the first admin, then you may "
                "remove them."
            )
            return
        hashed_password = pwd_context.hash(ADMIN_SEED_PASSWORD)
        cursor.execute(
            "INSERT INTO users (username, password, name, role) VALUES (%s, %s, %s, %s)",
            (ADMIN_SEED_USERNAME, hashed_password, ADMIN_SEED_NAME, "admin"),
        )
        cursor.close()


def authenticate_user(username: str, password: str):
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute(
            "SELECT id, username, password, role FROM users WHERE username = %s", (username,)
        )
        user = cursor.fetchone()
        cursor.close()
    if not user or not pwd_context.verify(password, user[2]):
        return None
    access_token = create_access_token({"sub": str(user[0]), "role": user[3], "username": user[1]})
    return {"id": user[0], "username": user[1], "role": user[3], "token": access_token}


def update_admin_credentials(user_id: int, new_username: str, new_password: str):
    hashed_password = pwd_context.hash(new_password)
    with get_db() as conn:
        cursor = conn.cursor()
        try:
            cursor.execute(
                "UPDATE users SET username = %s, password = %s WHERE id = %s",
                (new_username, hashed_password, user_id),
            )
            updated = cursor.rowcount > 0
        except psycopg2.IntegrityError:
            conn.rollback()
            updated = False
        cursor.close()
    return updated


def get_admin_username(user_id: int):
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT username FROM users WHERE id = %s", (user_id,))
        user = cursor.fetchone()
        cursor.close()
    return user[0] if user else "Unknown"


def create_access_token(data: dict):
    to_encode = data.copy()
    expire = datetime.now(timezone.utc) + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
