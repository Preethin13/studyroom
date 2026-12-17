"""Score the full pipeline (retrieval + similarity gate + Claude) on the gold questions.

    .venv/bin/python -m evals.run_generation

Needs ANTHROPIC_API_KEY. Spends a few cents: at most one low-effort Claude call per gold check
that passes the similarity gate (15 checks in total). NOT_SUPPORTED counts as a refusal.
"""

import json
import sys

from backend import llm
from backend.ask import GOLD_PATH, Catalog, _matches

SCOPES = ("speech", "slides", "all")


def run():
    if not llm.configured():
        sys.exit("Set ANTHROPIC_API_KEY (in your shell or in .env) to run the Claude evaluation.")
    catalog = Catalog()
    results = []
    for item in json.loads(GOLD_PATH.read_text()):
        for scope in SCOPES:
            got = catalog.ask(item["question"], scope)
            gate_passed = got["supported"]
            if gate_passed:
                text, cited = llm.write_answer(item["question"], got.pop("contexts"))
                if text:
                    got.update(answer=text, citation=cited[0]["citation"])
                else:  # model declined: NOT_SUPPORTED, a filter, or an API error
                    got = {"supported": False, "answer": "", "citation": None}
            results.append(
                {"id": item["id"], "scope": scope, "gate_passed": gate_passed, "ok": _matches(item, scope, got)}
            )
    summary = {s: sum(r["ok"] for r in results if r["scope"] == s) for s in SCOPES}
    return {"correct_per_scope": summary, "total_per_scope": len(results) // len(SCOPES), "results": results}


if __name__ == "__main__":
    report = run()
    print(json.dumps({k: v for k, v in report.items() if k != "results"}))
    for r in report["results"]:
        if not r["ok"]:
            print("FAIL", r["id"], r["scope"], "(gate passed)" if r["gate_passed"] else "(gate refused)")
