"""Hit@1, Recall@5, citation accuracy, and answer accuracy for B1, B2, and M."""

import json
from pathlib import Path

from qa.lecture import SYSTEMS, Lecture

QUESTIONS = json.loads((Path(__file__).resolve().parent / "questions.json").read_text())


def _rates(flags):
    n = len(flags)
    return {"n": n, "rate": (sum(flags) / n) if n else None}


def run(lecture=None):
    lecture = lecture or Lecture()
    if lecture.images is None and lecture.image_error is None:
        lecture.load_images()
    items = QUESTIONS["items"]
    answerable = [item for item in items if item["type"] != "unanswerable"]
    refused_only = [item for item in items if item["type"] == "unanswerable"]
    by_system = {}
    by_type = {}
    rows = []
    for system in SYSTEMS:
        hit1 = []
        recall5 = []
        citation = []
        answer = []
        false_refuse = []
        typed = {}
        for item in answerable:
            result = lecture.ask(item["question"], system)
            ranked = result["ranked"]
            top = ranked[:1]
            five = set(ranked[:5])
            gold = set(item["slides"])
            hit = bool(top and top[0] in gold)
            rec = bool(five & gold)
            cited = result["citation"]["slide"] if result["citation"] else None
            cite_ok = (not result["refused"]) and cited in gold
            text = (result["answer"] or "").lower()
            answer_ok = cite_ok and any(phrase.lower() in text for phrase in item["any_of"])
            hit1.append(hit)
            recall5.append(rec)
            citation.append(cite_ok)
            answer.append(answer_ok)
            false_refuse.append(result["refused"])
            bucket = typed.setdefault(item["type"], {"hit1": [], "recall5": [], "answer": []})
            bucket["hit1"].append(hit)
            bucket["recall5"].append(rec)
            bucket["answer"].append(answer_ok)
            rows.append(
                {
                    "id": item["id"],
                    "type": item["type"],
                    "system": system,
                    "hit1": hit,
                    "recall5": rec,
                    "refused": result["refused"],
                    "citation": cite_ok,
                    "answer": answer_ok,
                    "slide": cited,
                    "gold": item["slides"],
                }
            )
        true_refuse = []
        for item in refused_only:
            result = lecture.ask(item["question"], system)
            true_refuse.append(result["refused"])
            rows.append(
                {
                    "id": item["id"],
                    "type": item["type"],
                    "system": system,
                    "hit1": None,
                    "recall5": None,
                    "refused": result["refused"],
                    "citation": None,
                    "answer": None,
                    "slide": None,
                    "gold": [],
                }
            )
        by_system[system] = {
            "hit1": _rates(hit1),
            "recall5": _rates(recall5),
            "citation": _rates(citation),
            "answer": _rates(answer),
            "false_refuse": _rates(false_refuse),
            "true_refuse": _rates(true_refuse),
        }
        by_type[system] = {
            kind: {"hit1": _rates(flags["hit1"]), "recall5": _rates(flags["recall5"]), "answer": _rates(flags["answer"])}
            for kind, flags in typed.items()
        }
    return {
        "lecture": lecture.title,
        "image_index": lecture.images.name if lecture.images is not None else None,
        "image_error": lecture.image_error,
        "by_system": by_system,
        "by_type": by_type,
        "rows": rows,
    }


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
