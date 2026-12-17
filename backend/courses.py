"""The courses a student can open in Studyroom."""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROCESSED = ROOT / "data" / "processed"

COURSES = {
    "6.0001": {
        "id": "6.0001",
        "number": "6.0001",
        "title": "Introduction to Computer Science and Programming in Python",
        "term": "Fall 2016",
        "blurb": "Twelve lectures in Python, and the problem sets that follow them.",
        "short": "Python",
    },
    "18.404": {
        "id": "18.404",
        "number": "18.404",
        "title": "Theory of Computation",
        "term": "Fall 2020",
        "blurb": "Automata, computability, and complexity, from the lectures.",
        "short": "Theory",
        "db": PROCESSED / "catalog-18.404.sqlite",
        "index": PROCESSED / "vectors-18.404.faiss",
        "meta": PROCESSED / "vectors-18.404.meta.json",
    },
}


def public_list():
    listed = []
    for course in COURSES.values():
        ready = course["id"] == "6.0001" or course["meta"].exists()
        listed.append(
            {
                "id": course["id"],
                "number": course["number"],
                "title": course["title"],
                "term": course["term"],
                "blurb": course["blurb"],
                "short": course["short"],
                "ready": ready,
            }
        )
    return listed


def get(course_id):
    return COURSES.get(course_id or "6.0001", COURSES["6.0001"])
