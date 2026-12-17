"""Practice and tutoring that stay inside this course's own files.

A round hides which passage was spoken and which was printed on a slide.
The student names the spoken one, the lecture, and the shared word.
A request for finished code does not return steps copied from a hint ladder.
It stays closed until the student commits one word, then opens a single line.
"""

import random
import re
import sqlite3
import uuid
from pathlib import Path

from backend.ask import stem
from backend.plan import deadlines, study_range
from backend.progress import place, statuses

ROOT = Path(__file__).resolve().parents[1]
DB_PATH = ROOT / "data" / "processed" / "catalog.sqlite"

WORDS = (
    "function",
    "loop",
    "list",
    "string",
    "tuple",
    "recursion",
    "class",
    "dictionary",
    "bisection",
    "assert",
    "variable",
    "iteration",
)
THEORY_WORDS = (
    "automaton",
    "automata",
    "regular",
    "grammar",
    "turing",
    "decidable",
    "language",
    "complexity",
    "reduction",
    "tape",
)

_rounds = {}
_seals = {}


def _db(course):
    if course == "18.404":
        from backend.courses import COURSES

        return COURSES["18.404"]["db"]
    return DB_PATH


def _rows(course="6.0001"):
    conn = sqlite3.connect(_db(course))
    conn.row_factory = sqlite3.Row
    found = [
        dict(row)
        for row in conn.execute(
            "SELECT source_type, title, text, lecture, slide, start, end FROM chunks "
            "WHERE source_type IN ('speech', 'slide') AND lecture IS NOT NULL"
        )
    ]
    conn.close()
    return found


def _veil(text):
    text = re.sub(r"[^\x20-\x7e]", " ", text or "")
    text = re.sub(r"6\.0001|18\.404|6\.840", " ", text, flags=re.I)
    text = re.sub(r"lecture\s*\d+", " ", text, flags=re.I)
    text = re.sub(r"\bMIT\b", " ", text)
    return " ".join(text.split())[:380]


def _pair(course="6.0001"):
    rows = _rows(course)
    words = list(WORDS if course == "6.0001" else THEORY_WORDS)
    random.shuffle(words)
    lectures = list({row["lecture"] for row in rows})
    random.shuffle(lectures)
    for word in words:
        for lecture in lectures:
            spoken = [
                row
                for row in rows
                if row["source_type"] == "speech"
                and row["lecture"] == lecture
                and word in row["text"].lower()
                and len(row["text"]) > 140
            ]
            printed = [
                row
                for row in rows
                if row["source_type"] == "slide"
                and row["lecture"] == lecture
                and word in row["text"].lower()
                and len(row["text"]) > 80
            ]
            if not spoken or not printed:
                continue
            speech = _veil(random.choice(spoken)["text"])
            slide = _veil(random.choice(printed)["text"])
            if word not in speech.lower() or word not in slide.lower():
                continue
            if len(speech) < 80 or len(slide) < 80:
                continue
            return lecture, word, speech, slide
    return None


def new_round(course="6.0001"):
    found = _pair(course)
    if not found:
        return {"ok": False, "note": "No paired lecture line is ready."}
    lecture, word, speech, slide = found
    spoken_first = random.choice([True, False])
    left, right = (speech, slide) if spoken_first else (slide, speech)
    token = uuid.uuid4().hex[:12]
    _rounds[token] = {
        "spoken": "A" if spoken_first else "B",
        "lecture": lecture,
        "word": word,
    }
    return {
        "ok": True,
        "id": token,
        "prompt": (
            "Two lines from the same lecture. One was spoken. One was printed on a slide. "
            "Say which one was spoken, which lecture it is, and the course word they share."
        ),
        "a": left,
        "b": right,
    }


def grade_round(token, spoken, lecture, word):
    saved = _rounds.get(token or "")
    if not saved:
        return {"ok": False, "note": "That round expired. Start another."}
    said = (spoken or "").strip().upper()[:1]
    try:
        number = int(lecture)
    except (TypeError, ValueError):
        number = None
    guess = stem((word or "").strip().lower())
    source_ok = said == saved["spoken"]
    lecture_ok = number == saved["lecture"]
    word_ok = guess == saved["word"] or guess == stem(saved["word"])
    score = int(source_ok) + int(lecture_ok) + int(word_ok)
    return {
        "ok": True,
        "score": score,
        "total": 3,
        "source_ok": source_ok,
        "lecture_ok": lecture_ok,
        "word_ok": word_ok,
        "spoken": saved["spoken"],
        "lecture": saved["lecture"],
        "word": saved["word"],
        "note": "The check uses the lecture files only. Three marks: spoken or slide, lecture number, shared word.",
    }


def _line_for(lecture, word):
    rows = [
        row
        for row in _rows()
        if row["lecture"] == lecture and word in (row["text"] or "").lower() and len(row["text"]) > 80
    ]
    if not rows:
        rows = [row for row in _rows() if row["lecture"] == lecture and len(row["text"]) > 80]
    if not rows:
        return ""
    return _veil(random.choice(rows)["text"])


def seal(question):
    lecture = place()
    done = statuses()
    pending = [
        row
        for row in deadlines()
        if row["kind"] == "homework" and done.get(row["id"], {}).get("status") != "done"
    ]
    pending.sort(key=lambda row: row["session"])
    current = next((row for row in pending if row["session"] >= lecture), pending[0] if pending else None)
    topics = study_range(lecture)["topics"]
    target = topics[-1]["number"] if topics else lecture
    topic_text = (topics[-1]["topic"] if topics else "").lower()
    title = current["title"] if current else "the next problem set"
    word = ""
    for candidate in WORDS:
        if candidate in topic_text and _line_for(target, candidate):
            word = candidate
            break
    if not word:
        for candidate in WORDS:
            if _line_for(target, candidate):
                word = candidate
                break
    line = _line_for(target, word) if word else ""
    token = uuid.uuid4().hex[:12]
    _seals[token] = {"lecture": target, "word": word, "line": line, "title": title}
    return {
        "supported": True,
        "socratic": True,
        "sealed": True,
        "seal_id": token,
        "frozen": False,
        "answer": (
            f"I will not write {title}. "
            f"That work sits on lecture {target}. "
            "Commit one course word that lecture is built on. "
            "Then I open a single line from that lecture and stop."
        ),
        "steps": [],
        "citation": None,
    }


def commit_seal(token, word):
    saved = _seals.get(token or "")
    if not saved:
        return {"ok": False, "note": "That request expired. Ask for the work again."}
    guess = stem((word or "").strip().lower())
    expected = saved["word"]
    matched = bool(guess) and (guess == expected or guess == stem(expected))
    return {
        "ok": True,
        "matched": matched,
        "word": expected,
        "lecture": saved["lecture"],
        "line": saved["line"],
        "answer": (
            f"The line is open. The course word was {expected}. "
            "The program file stays unwritten."
            if matched
            else f"That word is not the one this line turns on. The course word was {expected}. The program file stays unwritten."
        ),
    }
