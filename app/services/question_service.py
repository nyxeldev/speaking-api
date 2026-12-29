from datetime import datetime, timezone

from fastapi import HTTPException

from app.db import PART_TABLES, get_db


def _table_for(part: str) -> str:
    table = PART_TABLES.get(part)
    if table is None:
        raise HTTPException(status_code=400, detail=f"Invalid part: {part}")
    return table


def track_visit(user_id, device_id, page, duration):
    with get_db() as conn:
        cursor = conn.cursor()
        start_time = datetime.now(timezone.utc)
        cursor.execute(
            "INSERT INTO visits (user_id, device_id, page, start_time, duration) VALUES (%s, %s, %s, %s, %s)",
            (user_id, device_id, page, start_time, duration),
        )
        cursor.close()


def get_metrics():
    with get_db() as conn:
        cursor = conn.cursor()

        cursor.execute("SELECT COUNT(DISTINCT user_id) FROM visits")
        total_users = cursor.fetchone()[0]

        cursor.execute("SELECT COUNT(*) FROM visits")
        total_visits = cursor.fetchone()[0]

        cursor.execute("SELECT AVG(duration) FROM visits")
        avg_time_spent = cursor.fetchone()[0] or 0

        cursor.execute(
            "SELECT id, user_id, device_id, page, start_time, duration FROM visits ORDER BY start_time DESC LIMIT 10"
        )
        recent_visits = [
            {
                "id": row[0],
                "user_id": row[1],
                "device_id": row[2],
                "page": row[3],
                "timestamp": row[4].isoformat(),
                "duration": row[5],
            }
            for row in cursor.fetchall()
        ]

        cursor.execute("SELECT user_id, SUM(duration) AS total_duration FROM visits GROUP BY user_id")
        user_durations = [{"user_id": row[0], "total_duration": row[1]} for row in cursor.fetchall()]

        cursor.close()

    return {
        "total_users": total_users,
        "total_visits": total_visits,
        "average_time_spent": int(avg_time_spent),
        "recent_visits": recent_visits,
        "user_durations": user_durations,
    }


def get_all_questions(part=None, random_order=False, limit=None):
    order_clause = "ORDER BY RANDOM()" if random_order else "ORDER BY id"
    limit_clause = f"LIMIT {int(limit)}" if limit else ""
    with get_db() as conn:
        cursor = conn.cursor()
        if part:
            table = _table_for(part)
            cursor.execute(f"SELECT id, question FROM {table} {order_clause} {limit_clause}")
            questions = [{"id": row[0], "question": row[1]} for row in cursor.fetchall()]
        else:
            questions = []
            for p, table in PART_TABLES.items():
                cursor.execute(f"SELECT id, question FROM {table} ORDER BY id")
                questions.extend({"id": row[0], "part": p, "question": row[1]} for row in cursor.fetchall())
        cursor.close()
    return questions


def get_question_by_id(part, question_id):
    table = _table_for(part)
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute(f"SELECT question FROM {table} WHERE id = %s", (question_id,))
        result = cursor.fetchone()
        cursor.close()
    return result[0] if result else None


def add_question(part, question):
    table = _table_for(part)
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute(f"INSERT INTO {table} (question) VALUES (%s) RETURNING id", (question,))
        new_id = cursor.fetchone()[0]
        cursor.close()
    return new_id


def delete_question(part, question_id):
    table = _table_for(part)
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute(f"DELETE FROM {table} WHERE id = %s", (question_id,))
        deleted = cursor.rowcount > 0
        cursor.close()
    return deleted


def update_question(part, question_id, new_question):
    table = _table_for(part)
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute(f"UPDATE {table} SET question = %s WHERE id = %s", (new_question, question_id))
        updated = cursor.rowcount > 0
        cursor.close()
    return updated


def search_questions(query):
    results = []
    with get_db() as conn:
        cursor = conn.cursor()
        for part, table in PART_TABLES.items():
            cursor.execute(f"SELECT id, question FROM {table} WHERE question ILIKE %s", (f"%{query}%",))
            results.extend({"id": row[0], "part": part, "question": row[1]} for row in cursor.fetchall())
        cursor.close()
    return results


def get_question_count():
    counts = {}
    with get_db() as conn:
        cursor = conn.cursor()
        for part, table in PART_TABLES.items():
            cursor.execute(f"SELECT COUNT(*) FROM {table}")
            counts[part] = cursor.fetchone()[0]
        cursor.close()
    return counts


def import_questions(questions_data):
    success_count = 0
    with get_db() as conn:
        cursor = conn.cursor()
        for item in questions_data:
            part = item.get("part")
            question = item.get("question")
            table = PART_TABLES.get(part)
            if table and question and question.strip():
                cursor.execute(f"INSERT INTO {table} (question) VALUES (%s)", (question,))
                success_count += 1
        cursor.close()
    return success_count
