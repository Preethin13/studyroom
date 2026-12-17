"""Build a lecture catalog for a course that is not the live 6.0001 index.

    .venv/bin/python -m ingestion.build_lecture_catalog 18.404

Speech and slide text only. Assignment solution files are left out.
"""

import json
import sqlite3
import sys

from backend.courses import COURSES, ROOT


def collect(course_dir):
    rows = []
    for path in sorted((course_dir / "processed").glob("lec*.json")):
        lecture = json.loads(path.read_text())
        number = lecture["number"]
        for passage in lecture.get("passages") or []:
            text = " ".join((passage.get("text") or "").split())
            if len(text) < 8:
                continue
            rows.append(
                {
                    "source_type": "speech",
                    "title": f"Lecture {number} speech",
                    "path": str(path),
                    "lecture": number,
                    "slide": None,
                    "start": passage.get("start"),
                    "end": passage.get("end"),
                    "page": None,
                    "text": text,
                }
            )
        for slide in lecture.get("slides") or []:
            text = " ".join((slide.get("text") or "").split())
            if len(text) < 8:
                continue
            rows.append(
                {
                    "source_type": "slide",
                    "title": f"Lecture {number} slide {slide['number']}",
                    "path": str(lecture.get("slides_file") or path),
                    "lecture": number,
                    "slide": slide["number"],
                    "start": None,
                    "end": None,
                    "page": None,
                    "text": text,
                }
            )
    return rows


def write(db_path, rows):
    db_path.parent.mkdir(parents=True, exist_ok=True)
    if db_path.exists():
        db_path.unlink()
    conn = sqlite3.connect(db_path)
    conn.execute(
        """
        CREATE TABLE chunks (
            id INTEGER PRIMARY KEY,
            source_type TEXT NOT NULL,
            title TEXT NOT NULL,
            path TEXT NOT NULL,
            lecture INTEGER,
            slide INTEGER,
            start REAL,
            end REAL,
            page INTEGER,
            text TEXT NOT NULL
        )
        """
    )
    conn.executemany(
        """
        INSERT INTO chunks (
            source_type, title, path, lecture, slide, start, end, page, text
        ) VALUES (
            :source_type, :title, :path, :lecture, :slide, :start, :end, :page, :text
        )
        """,
        rows,
    )
    conn.commit()
    conn.close()


def main():
    course_id = sys.argv[1] if len(sys.argv) > 1 else "18.404"
    course = COURSES[course_id]
    rows = collect(ROOT / "course" / course_id)
    write(course["db"], rows)
    print(f"chunks {len(rows)} -> {course['db']}")


if __name__ == "__main__":
    main()
