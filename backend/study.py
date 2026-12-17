"""What the student should read for the lecture they are on."""

import sqlite3

from backend.ask import DB_PATH
from backend.plan import deadlines, sessions
from backend.progress import place, set_status, statuses


def _db(course):
    if course == "18.404":
        from backend.courses import COURSES

        return COURSES["18.404"]["db"]
    return DB_PATH


def _passage(course, lecture):
    conn = sqlite3.connect(_db(course))
    conn.row_factory = sqlite3.Row
    row = conn.execute(
        """
        SELECT title, text FROM chunks
        WHERE lecture = ? AND source_type = 'slide' AND length(text) BETWEEN 80 AND 500
        ORDER BY length(text) DESC
        LIMIT 1
        """,
        (lecture,),
    ).fetchone()
    if row is None:
        row = conn.execute(
            """
            SELECT title, text FROM chunks
            WHERE lecture = ? AND source_type = 'speech' AND length(text) BETWEEN 80 AND 500
            ORDER BY length(text) DESC
            LIMIT 1
            """,
            (lecture,),
        ).fetchone()
    conn.close()
    if row is None:
        return {"title": "", "text": ""}
    return {"title": row["title"], "text": " ".join(row["text"].split())}


def _next_item(course, lecture):
    done = statuses()
    pending = [
        row
        for row in deadlines(course)
        if done.get(row["id"], {}).get("status") != "done" and row["session"] >= lecture
    ]
    pending.sort(key=lambda row: row["session"])
    if not pending:
        return None
    row = pending[0]
    return {"title": row["title"], "session": row["session"]}


def review_id(course, lecture):
    return f"review:{course}:{lecture}"


def study_card(course="6.0001"):
    lecture = place(course)
    topics = {row["number"]: row["topic"] for row in sessions(course)}
    passage = _passage(course, lecture)
    reviewed = statuses().get(review_id(course, lecture), {}).get("status") == "done"
    return {
        "lecture": lecture,
        "topic": topics.get(lecture, ""),
        "passage": passage["text"],
        "source": passage["title"],
        "next": _next_item(course, lecture),
        "reviewed": reviewed,
    }


def mark_reviewed(course="6.0001"):
    lecture = place(course)
    set_status(review_id(course, lecture), "done")
    return study_card(course)
