"""SciQ, a public science-question dataset from the Allen Institute for AI.

The course index is left alone. SciQ passages are embedded with the same
bi-encoder (BGE) and stored in their own FAISS cosine index. A test question
counts as found when its textbook paragraph is among the nearest vectors.
"""

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw" / "datasets" / "sciq"
REPORT = ROOT / "data" / "processed" / "sciq_report.json"

SOURCE = "Allen Institute for AI, SciQ (Welbl, Liu, and Gardner, 2017)"


def _split_path(name):
    matches = [path for path in RAW.rglob(f"{name}.json") if "__MACOSX" not in path.parts]
    if not matches:
        raise FileNotFoundError(f"Missing SciQ {name}.json under {RAW}")
    return matches[0]


def load_split(name):
    return json.loads(_split_path(name).read_text())


def support_text(row):
    return " ".join((row.get("support") or "").split())


def unique_passages(rows):
    """One vector per distinct textbook paragraph."""
    passages = []
    index = {}
    for row in rows:
        text = support_text(row)
        if len(text) < 20 or text in index:
            continue
        index[text] = len(passages)
        passages.append(text)
    return passages, index


def report():
    try:
        return json.loads(REPORT.read_text())
    except (OSError, ValueError):
        return None
