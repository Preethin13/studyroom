"""Compare dense (BGE + FAISS) retrieval with the old BM25 baseline.

    .venv/bin/python -m evals.run_retrieval

A question is a hit at k when one of the top-k chunks is from the expected lecture and
contains the expected phrase. Prints recall@1/@5/@10 and MRR per method and question set.
"""

import json
import sys
from pathlib import Path

from backend.ask import Catalog
from qa.bm25 import BM25, tokenize

DATASETS = {"starter": "starter.json", "paraphrase": "paraphrase.json"}
KS = (1, 5, 10)


def methods(catalog):
    bm25 = BM25([tokenize(row["text"]) for row in catalog.rows])

    def lexical(q):
        return [i for i, _ in bm25.rank(q, limit=50)]

    def dense(q):
        return [i for i, _ in catalog.store.search(catalog.embedder.query(q), 50)]

    return {"bm25_baseline": lexical, "dense_bge": dense}


def run(dataset="starter", catalog=None):
    catalog = catalog or Catalog()
    rows = catalog.rows
    items = json.loads(Path(__file__).with_name(DATASETS[dataset]).read_text())
    report = {}
    for name, fn in methods(catalog).items():
        hits = {k: 0 for k in KS}
        rr = 0.0
        for item in items:
            first = None
            for rank, idx in enumerate(fn(item["question"]), start=1):
                if rows[idx]["lecture"] == item["lecture"] and item["phrase"].lower() in rows[idx]["text"].lower():
                    first = rank
                    break
            if first:
                rr += 1 / first
                for k in KS:
                    hits[k] += first <= k
        report[name] = {
            **{f"recall@{k}": round(hits[k] / len(items), 3) for k in KS},
            "mrr": round(rr / len(items), 3),
        }
    return report


if __name__ == "__main__":
    shared = Catalog()
    for name in sys.argv[1:] or DATASETS:
        print(name, json.dumps(run(name, shared)))
