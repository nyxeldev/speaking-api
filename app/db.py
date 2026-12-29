from contextlib import contextmanager

import psycopg2

from app.config import DATABASE_URL
from app.seed_questions import PART1_QUESTIONS, PART2_QUESTIONS, PART3_QUESTIONS

PART_TABLES = {"part1": "part1_questions", "part2": "part2_questions", "part3": "part3_questions"}


@contextmanager
def get_db():
    conn = psycopg2.connect(DATABASE_URL)
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db():
    """Create tables if they don't exist yet and seed starter data only when
    a table is empty. Never drops existing data — safe to call on every boot."""
    with get_db() as conn:
        cursor = conn.cursor()

        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
                id SERIAL PRIMARY KEY,
                username TEXT UNIQUE NOT NULL,
                password TEXT NOT NULL,
                name TEXT NOT NULL,
                role TEXT NOT NULL DEFAULT 'user'
            )
            """
        )

        for table in PART_TABLES.values():
            cursor.execute(
                f"""
                CREATE TABLE IF NOT EXISTS {table} (
                    id SERIAL PRIMARY KEY,
                    question TEXT NOT NULL
                )
                """
            )

        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS visits (
                id SERIAL PRIMARY KEY,
                user_id TEXT NOT NULL,
                device_id TEXT NOT NULL,
                page TEXT NOT NULL,
                start_time TIMESTAMPTZ NOT NULL,
                duration INTEGER NOT NULL
            )
            """
        )

        initial_questions = {
            "part1": PART1_QUESTIONS,
            "part2": PART2_QUESTIONS,
            "part3": PART3_QUESTIONS,
        }
        for part, table in PART_TABLES.items():
            cursor.execute(f"SELECT COUNT(*) FROM {table}")
            if cursor.fetchone()[0] == 0:
                for question in initial_questions[part]:
                    cursor.execute(f"INSERT INTO {table} (question) VALUES (%s)", (question,))

        cursor.close()
