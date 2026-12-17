"""Local record of where the student is and which items are done."""

import sqlite3
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DB_PATH = ROOT / "data" / "processed" / "progress.sqlite"


def connect():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS place (
            id INTEGER PRIMARY KEY CHECK (id = 1),
            lecture INTEGER NOT NULL
        )
        """
    )
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS items (
            item_id TEXT PRIMARY KEY,
            status TEXT NOT NULL,
            updated TEXT NOT NULL
        )
        """
    )
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS attempts (
            id INTEGER PRIMARY KEY,
            kind TEXT NOT NULL,
            score INTEGER NOT NULL,
            total INTEGER NOT NULL,
            created TEXT NOT NULL
        )
        """
    )
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS concept_results (
            id INTEGER PRIMARY KEY,
            lecture INTEGER NOT NULL,
            prompt TEXT NOT NULL,
            ok INTEGER NOT NULL,
            created TEXT NOT NULL
        )
        """
    )
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS asks (
            id INTEGER PRIMARY KEY,
            scope TEXT NOT NULL,
            created TEXT NOT NULL
        )
        """
    )
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS escalations (
            id INTEGER PRIMARY KEY,
            question TEXT NOT NULL,
            created TEXT NOT NULL
        )
        """
    )
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS notes (
            id INTEGER PRIMARY KEY,
            lecture INTEGER,
            text TEXT NOT NULL,
            created TEXT NOT NULL
        )
        """
    )
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS flags (
            id INTEGER PRIMARY KEY CHECK (id = 1),
            frozen INTEGER NOT NULL
        )
        """
    )
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS course_place (
            course TEXT PRIMARY KEY,
            lecture INTEGER NOT NULL
        )
        """
    )
    conn.execute("INSERT OR IGNORE INTO place (id, lecture) VALUES (1, 1)")
    conn.execute("INSERT OR IGNORE INTO flags (id, frozen) VALUES (1, 0)")
    conn.commit()
    return conn


def place(course="6.0001"):
    conn = connect()
    row = conn.execute("SELECT lecture FROM course_place WHERE course = ?", (course,)).fetchone()
    if row is not None:
        lecture = row["lecture"]
    elif course == "6.0001":
        lecture = conn.execute("SELECT lecture FROM place WHERE id = 1").fetchone()["lecture"]
    else:
        lecture = 1
    conn.close()
    return lecture


def set_place(lecture, limit=12, course="6.0001"):
    lecture = max(1, min(limit, int(lecture)))
    conn = connect()
    conn.execute(
        """
        INSERT INTO course_place (course, lecture) VALUES (?, ?)
        ON CONFLICT(course) DO UPDATE SET lecture = excluded.lecture
        """,
        (course, lecture),
    )
    if course == "6.0001":
        conn.execute("UPDATE place SET lecture = ? WHERE id = 1", (lecture,))
    conn.commit()
    conn.close()
    return lecture


def statuses():
    conn = connect()
    rows = conn.execute("SELECT item_id, status, updated FROM items").fetchall()
    conn.close()
    return {row["item_id"]: {"status": row["status"], "updated": row["updated"]} for row in rows}


def set_status(item_id, status):
    if status not in {"todo", "done"}:
        status = "todo"
    conn = connect()
    conn.execute(
        """
        INSERT INTO items (item_id, status, updated) VALUES (?, ?, ?)
        ON CONFLICT(item_id) DO UPDATE SET status = excluded.status, updated = excluded.updated
        """,
        (item_id, status, datetime.now(timezone.utc).isoformat(timespec="seconds")),
    )
    conn.commit()
    conn.close()
    return status


def save_attempt(kind, score, total):
    conn = connect()
    conn.execute(
        "INSERT INTO attempts (kind, score, total, created) VALUES (?, ?, ?, ?)",
        (kind, score, total, datetime.now(timezone.utc).isoformat(timespec="seconds")),
    )
    conn.commit()
    conn.close()


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def record_concepts(results):
    conn = connect()
    for row in results:
        lecture = 0
        item_id = row.get("id") or ""
        if item_id.startswith("lec"):
            lecture = int(item_id.split("-")[0].replace("lec", "") or 0)
        conn.execute(
            "INSERT INTO concept_results (lecture, prompt, ok, created) VALUES (?, ?, ?, ?)",
            (lecture, (row.get("prompt") or "")[:240], 1 if row.get("ok") else 0, now()),
        )
    conn.commit()
    conn.close()


def concept_rows():
    conn = connect()
    rows = conn.execute(
        "SELECT lecture, prompt, ok FROM concept_results ORDER BY id DESC LIMIT 200"
    ).fetchall()
    conn.close()
    return [dict(row) for row in rows]


def log_ask(scope):
    conn = connect()
    conn.execute("INSERT INTO asks (scope, created) VALUES (?, ?)", (scope, now()))
    conn.commit()
    conn.close()


def ask_counts():
    conn = connect()
    rows = conn.execute("SELECT scope, COUNT(*) AS n FROM asks GROUP BY scope").fetchall()
    conn.close()
    return {row["scope"]: row["n"] for row in rows}


def log_escalation(question):
    conn = connect()
    conn.execute(
        "INSERT INTO escalations (question, created) VALUES (?, ?)",
        (question[:300], now()),
    )
    count = conn.execute("SELECT COUNT(*) AS n FROM escalations").fetchone()["n"]
    conn.commit()
    conn.close()
    return count


def escalations():
    conn = connect()
    rows = conn.execute(
        "SELECT id, question, created FROM escalations ORDER BY id DESC LIMIT 20"
    ).fetchall()
    conn.close()
    return [dict(row) for row in rows]


def frozen():
    conn = connect()
    value = conn.execute("SELECT frozen FROM flags WHERE id = 1").fetchone()["frozen"]
    conn.close()
    return bool(value)


def set_frozen(value):
    conn = connect()
    conn.execute("UPDATE flags SET frozen = ? WHERE id = 1", (1 if value else 0,))
    if not value:
        conn.execute("DELETE FROM escalations")
    conn.commit()
    conn.close()


def add_note(lecture, text):
    conn = connect()
    conn.execute(
        "INSERT INTO notes (lecture, text, created) VALUES (?, ?, ?)",
        (lecture, text[:500], now()),
    )
    conn.commit()
    conn.close()


def notes():
    conn = connect()
    rows = conn.execute(
        "SELECT id, lecture, text, created FROM notes ORDER BY id DESC LIMIT 20"
    ).fetchall()
    conn.close()
    return [dict(row) for row in rows]


def attempts():
    conn = connect()
    rows = conn.execute(
        "SELECT id, kind, score, total, created FROM attempts ORDER BY id DESC LIMIT 12"
    ).fetchall()
    conn.close()
    return [dict(row) for row in rows]
