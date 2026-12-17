"""Scored practice from the 6.0001 in-class questions."""

import json
import random
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BANK_PATH = ROOT / "evals" / "inclass.json"


def _bank():
    return json.loads(BANK_PATH.read_text())


def _public(item):
    return {
        "id": item["id"],
        "lecture": item["lecture"],
        "prompt": item["prompt"],
        "choices": item["choices"],
    }


def checkin_counts():
    counts = {}
    for item in _bank():
        counts[item["lecture"]] = counts.get(item["lecture"], 0) + 1
    return [{"lecture": lecture, "count": counts[lecture]} for lecture in sorted(counts)]


def checkins(lecture=None):
    return [_public(item) for item in _bank() if lecture is None or item["lecture"] == lecture]


def final_questions(count=5):
    bank = _bank()
    picked = random.sample(bank, k=min(count, len(bank)))
    return [_public(item) for item in picked]


def grade(answers):
    bank = {item["id"]: item for item in _bank()}
    results = []
    correct = 0
    for row in answers:
        item = bank.get(row.get("id"))
        if not item:
            continue
        choice = (row.get("choice") or "").strip()
        ok = choice == item["answer"]
        correct += int(ok)
        results.append(
            {
                "id": item["id"],
                "prompt": item["prompt"],
                "choice": choice,
                "answer": item["answer"],
                "reason": f"The in-class page marks “{item['answer']}”.",
                "ok": ok,
            }
        )
    return {"score": correct, "total": len(results), "results": results}


def grade_final(answers):
    return grade(answers)
