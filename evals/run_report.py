"""Constructive evaluation of retrieval and the answer gate.

    HF_HUB_OFFLINE=1 .venv/bin/python -m evals.run_report

Writes evals/evaluation_report.json. Does not change the model or the threshold.
A hit at rank k means a top-k passage is from the expected lecture and contains
the expected phrase. The gate score is whether ask() answers or refuses as required.
"""

import json
from pathlib import Path

from backend.ask import Catalog
from evals.run_retrieval import methods, run

OUT = Path(__file__).with_name("evaluation_report.json")
SCIQ = Path(__file__).resolve().parents[1] / "data" / "processed" / "sciq_report.json"


def misses(catalog, dataset):
    rows = catalog.rows
    items = json.loads(Path(__file__).with_name(f"{dataset}.json").read_text())
    dense = methods(catalog)["dense_bge"]
    missed = []
    for item in items:
        first = None
        for rank, idx in enumerate(dense(item["question"]), start=1):
            if rows[idx]["lecture"] == item["lecture"] and item["phrase"].lower() in rows[idx]["text"].lower():
                first = rank
                break
        if first is None or first > 1:
            missed.append({
                "id": item["id"],
                "question": item["question"],
                "lecture": item["lecture"],
                "phrase": item["phrase"],
                "first_hit_rank": first,
            })
    return missed


def main():
    catalog = Catalog()
    retrieval = {name: run(name, catalog) for name in ("starter", "paraphrase")}
    gold = catalog.evaluate()
    starter_gate = catalog.evaluate_starter()
    sciq = None
    if SCIQ.exists():
        raw = json.loads(SCIQ.read_text())
        sciq = {
            "evaluated": raw["evaluated"],
            "recall_at_1": raw["recall_at_1"],
            "recall_at_5": raw["recall_at_5"],
            "passages": raw["passages"],
            "note": "Separate index. Not used to answer course questions. Retrieval only; three examples were written.",
        }
    report = {
        "system": "BAAI/bge-small-en-v1.5, FAISS IndexFlatIP, cosine, top 4, gate 0.65",
        "retrieval": retrieval,
        "retrieval_notes": {
            "starter_n": 48,
            "paraphrase_n": 14,
            "hit": "expected lecture and expected phrase in the passage",
            "dense_not_first": {
                "starter": misses(catalog, "starter"),
                "paraphrase": misses(catalog, "paraphrase"),
            },
        },
        "answer_gate": {
            "gold": gold["summary"],
            "gold_failures": [row for row in gold["results"] if not row["ok"]],
            "starter": {"correct": starter_gate["correct"], "total": starter_gate["total"]},
            "starter_failures": [row["id"] for row in starter_gate["results"] if not row["ok"]],
        },
        "sciq": sciq,
        "not_measured": "Claude's NOT_SUPPORTED replies on the gold checks have not been scored.",
    }
    OUT.write_text(json.dumps(report, indent=2))
    print(json.dumps({
        "retrieval": retrieval,
        "gold": gold["summary"],
        "starter_gate": report["answer_gate"]["starter"],
        "gold_failures": [f"{row['id']}/{row['scope']}" for row in report["answer_gate"]["gold_failures"]],
        "starter_failures": report["answer_gate"]["starter_failures"],
        "dense_not_first_starter": [row["id"] for row in report["retrieval_notes"]["dense_not_first"]["starter"]],
        "dense_not_first_paraphrase": [row["id"] for row in report["retrieval_notes"]["dense_not_first"]["paraphrase"]],
    }, indent=2))
    print("wrote", OUT)


if __name__ == "__main__":
    main()
