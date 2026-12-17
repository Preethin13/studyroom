"""FAISS vector index over catalog chunks, persisted next to the catalog."""

import hashlib
import json
from pathlib import Path

# isort: off
# Order matters: config sets the OpenMP workaround, and torch must load before faiss
# (the reverse order segfaults on macOS). Do not let a formatter reorder this block.
from backend import config  # noqa: F401
import torch  # noqa: F401
import faiss
import numpy as np
# isort: on

faiss.omp_set_num_threads(1)  # exact search over ~1.5k vectors; avoids clashing with torch's OpenMP

ROOT = Path(__file__).resolve().parents[1]
INDEX_PATH = ROOT / "data" / "processed" / "vectors.faiss"
META_PATH = ROOT / "data" / "processed" / "vectors.meta.json"


def fingerprint(model_name, texts):
    digest = hashlib.sha256(model_name.encode())
    for text in texts:
        digest.update(b"\0" + text.encode())
    return digest.hexdigest()


class VectorStore:
    """Exact inner-product search (IndexFlatIP). Position i in the index = row i of the catalog."""

    def __init__(self, index):
        self.index = index

    @classmethod
    def build(cls, texts, embedder):
        vectors = embedder.passages(texts)
        index = faiss.IndexFlatIP(vectors.shape[1])
        index.add(vectors)
        return cls(index)

    def save(self, model_name, texts, index_path=INDEX_PATH, meta_path=META_PATH):
        index_path.parent.mkdir(parents=True, exist_ok=True)
        faiss.write_index(self.index, str(index_path))
        meta_path.write_text(json.dumps({
            "fingerprint": fingerprint(model_name, texts),
            "count": len(texts),
            "model": model_name,
            "dimension": int(self.index.d),
            "metric": "cosine",
            "algorithm": "faiss-index-flat-ip",
        }))

    @classmethod
    def load(cls, model_name, texts, index_path=INDEX_PATH, meta_path=META_PATH):
        """Return the stored index, or None when it is missing or stale for these texts/model."""
        try:
            meta = json.loads(meta_path.read_text())
            index = faiss.read_index(str(index_path))
        except (OSError, ValueError, RuntimeError):
            return None
        if meta.get("count") != len(texts) or meta.get("fingerprint") != fingerprint(model_name, texts):
            return None
        return cls(index)

    def search(self, query_vector, k=8, allowed=None):
        """Top-k (position, cosine) pairs, optionally restricted to `allowed` row positions."""
        params = None
        if allowed is not None:
            if not len(allowed):
                return []
            params = faiss.SearchParameters()
            params.sel = faiss.IDSelectorBatch(np.asarray(sorted(allowed), dtype=np.int64))
        scores, ids = self.index.search(query_vector, k, params=params)
        return [(int(i), float(s)) for i, s in zip(ids[0], scores[0]) if i >= 0]


def describe(meta_path=META_PATH):
    """What is stored on disk: one vector per course chunk, cosine over L2-normalised embeddings."""
    try:
        meta = json.loads(meta_path.read_text())
    except (OSError, ValueError):
        return None
    if "count" not in meta:
        return None
    return {
        "count": meta["count"],
        "dimension": meta.get("dimension"),
        "metric": meta.get("metric", "cosine"),
        "model": meta.get("model"),
        "algorithm": meta.get("algorithm", "faiss-index-flat-ip"),
    }
