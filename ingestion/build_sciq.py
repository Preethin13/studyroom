"""Embed SciQ textbook paragraphs and score dense retrieval on the test questions.

    .venv/bin/python -m ingestion.build_sciq

SciQ is public: http://data.allenai.org/sciq/
Method: bi-encoder dense retrieval. Algorithm: cosine similarity in FAISS.
Claude, when a key is set, writes three answers from the retrieved paragraph only.
"""

import json

from backend.embed import Embedder
from backend.sciq import REPORT, SOURCE, load_split, support_text, unique_passages
from backend.vectorstore import VectorStore

INDEX = REPORT.parent / "sciq.faiss"
META = REPORT.parent / "sciq.meta.json"
PASSAGES = REPORT.parent / "sciq_passages.json"


def main():
    rows = []
    for name in ("train", "valid", "test"):
        rows.extend(load_split(name))
    passages, locate = unique_passages(rows)
    print(f"embedding {len(passages)} SciQ paragraphs")
    embedder = Embedder()
    store = VectorStore.build(passages, embedder)
    store.save(embedder.name, passages, INDEX, META)
    PASSAGES.write_text(json.dumps(passages))

    questions = []
    for row in load_split("test"):
        text = support_text(row)
        if text in locate:
            questions.append(row)
    print(f"scoring {len(questions)} test questions")
    at1 = at5 = 0
    examples = []
    for row in questions:
        hits = store.search(embedder.query(row["question"]), 5)
        ids = [item[0] for item in hits]
        gold = locate[support_text(row)]
        found1 = bool(ids) and ids[0] == gold
        found5 = gold in ids
        at1 += int(found1)
        at5 += int(found5)
        if found1 and len(examples) < 3:
            examples.append(
                {
                    "question": row["question"],
                    "answer": row["correct_answer"],
                    "passage": passages[gold][:500],
                    "rank": 1,
                }
            )
    _write_examples(examples)
    result = {
        "dataset": "SciQ",
        "source": SOURCE,
        "url": "http://data.allenai.org/sciq/",
        "method": "dense passage retrieval (bi-encoder)",
        "model": embedder.name,
        "algorithm": "cosine similarity, FAISS IndexFlatIP",
        "passages": len(passages),
        "dimension": int(store.index.d),
        "evaluated": len(questions),
        "recall_at_1": at1,
        "recall_at_5": at5,
        "examples": examples,
    }
    REPORT.write_text(json.dumps(result, indent=2))
    print(f"top 1: {at1} of {len(questions)}")
    print(f"top 5: {at5} of {len(questions)}")
    print(REPORT)


def _write_examples(examples):
    from backend.rag import writer

    if not writer.enabled():
        return
    for example in examples:
        text, _cited = writer.write_answer(
            example["question"],
            [{"text": example["passage"], "citation": {"title": "SciQ textbook paragraph"}}],
        )
        if text:
            example["written"] = text


if __name__ == "__main__":
    main()
