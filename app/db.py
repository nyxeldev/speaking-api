from contextlib import contextmanager

import psycopg2

from app.config import DATABASE_URL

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
            "part1": [
                "What is your favorite hobby and why?",
                "Where are you from, and what is it like?",
                "Do you prefer to study alone or with others?",
                "What kind of music do you enjoy listening to?",
                "How do you usually spend your weekends?",
            ],
            "part2": [
                "Describe a memorable holiday you have had.",
                "Talk about a book you have read recently.",
                "Describe a person who has influenced you.",
                "Talk about a place you would like to visit.",
                "Describe a time when you helped someone.",
            ],
            "part3": [
                "What are the benefits of international travel?",
                "How does technology affect the way people communicate?",
                "What are the advantages and disadvantages of living in a big city?",
                "How can governments encourage people to live more sustainably?",
                "Why is it important to preserve cultural heritage?",
            ],
        }
        for part, table in PART_TABLES.items():
            cursor.execute(f"SELECT COUNT(*) FROM {table}")
            if cursor.fetchone()[0] == 0:
                for question in initial_questions[part]:
                    cursor.execute(f"INSERT INTO {table} (question) VALUES (%s)", (question,))

        cursor.close()
