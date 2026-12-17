"""Build question and answer pairs from the course files already on this computer."""

import json
import random
import re
import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DB_PATH = ROOT / "data" / "processed" / "catalog.sqlite"
OUT_PATH = Path(__file__).resolve().parent / "course_qa.jsonl"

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
    "abstraction",
    "inheritance",
    "complexity",
    "search",
    "sort",
    "scope",
    "mutable",
    "debug",
)


def clean(text):
    text = re.sub(r"[^\x20-\x7e]", " ", text or "")
    return " ".join(text.split())


def answer_from(text, word):
    parts = re.split(r"(?<=[.?!])\s+", text)
    for part in parts:
        lower = part.lower()
        if word not in lower:
            continue
        if "follow along" in lower or "download slide" in lower:
            continue
        if 45 <= len(part) <= 260:
            return part.strip()
    return ""


def prompt(question, passage):
    return (
        "Explain this course passage to a student in two sentences. "
        f"Question: {question.strip()} Passage: {passage[:900]}"
    )


def pairs():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    rows = [
        dict(row)
        for row in conn.execute(
            "SELECT source_type, text, lecture FROM chunks "
            "WHERE source_type IN ('speech', 'slide') AND lecture IS NOT NULL"
        )
    ]
    conn.close()
    random.seed(14)
    random.shuffle(rows)
    found = []
    seen = set()
    for row in rows:
        text = clean(row["text"])
        if len(text) < 80:
            continue
        lower = text.lower()
        word = next((item for item in WORDS if item in lower), "")
        if not word:
            continue
        answer = answer_from(text, word)
        if not answer:
            continue
        key = (row["lecture"], word, answer[:80])
        if key in seen:
            continue
        seen.add(key)
        question = f"What does the course say about {word}?"
        found.append(
            {
                "lecture": row["lecture"],
                "word": word,
                "question": question,
                "passage": text[:900],
                "answer": answer,
                "prompt": prompt(question, text),
            }
        )
        if len(found) >= 160:
            break
    return found


def main():
    found = pairs()
    OUT_PATH.write_text("".join(json.dumps(row) + "\n" for row in found))
    print(f"wrote {len(found)} pairs to {OUT_PATH}")


if __name__ == "__main__":
    main()
