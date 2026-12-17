"""Practice questions for 18.404, taken from the final sample and the problem sets."""

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BANK_PATH = ROOT / "evals" / "toc_questions.json"


def _bank():
    return json.loads(BANK_PATH.read_text())


def packet():
    data = _bank()
    return {
        "note": data["note"],
        "source": data["source"],
        "questions": [
            {
                "id": item["id"],
                "lecture": item["lecture"],
                "prompt": item["prompt"],
                "choices": item["choices"],
            }
            for item in data["questions"]
        ],
        "sets": data["sets"],
    }


def grade(answers):
    bank = {item["id"]: item for item in _bank()["questions"]}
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
                "reason": item["reason"],
                "ok": ok,
            }
        )
    return {"score": correct, "total": len(results), "results": results}
