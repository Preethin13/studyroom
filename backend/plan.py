"""Course plan for 6.0001 Fall 2016, taken from the syllabus and problem-set files."""

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PLAN_PATH = ROOT / "course" / "6.0001" / "plan.json"
SYLLABUS = "course/6.0001/materials/pages/syllabus/index.html"
CALENDAR = SYLLABUS


def _plan(course="6.0001"):
    path = ROOT / "course" / course / "plan.json"
    if not path.exists():
        path = PLAN_PATH
    return json.loads(path.read_text())


def sessions(course="6.0001"):
    return _plan(course)["sessions"]


def deadlines(course="6.0001"):
    return _plan(course)["deadlines"]


def grading(course="6.0001"):
    return _plan(course)["grading"]


def rules(course="6.0001"):
    return _plan(course)["rules"]


def plan_note(course="6.0001"):
    return _plan(course).get("note") or "This is the class plan. Mark an item done when you finish it."


def study_range(place, course="6.0001"):
    due_sessions = [row["session"] for row in deadlines(course)]
    previous = max([0] + [session for session in due_sessions if session < place])
    upcoming = [session for session in due_sessions if session >= place]
    end = upcoming[0] if upcoming else sessions(course)[-1]["number"]
    topics = [
        {"number": row["number"], "topic": row["topic"]}
        for row in sessions(course)
        if previous < row["number"] <= end
    ]
    return {"from": previous + 1, "to": end, "topics": topics}
