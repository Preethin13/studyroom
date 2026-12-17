"""Sentence-embedding model (BGE) used for retrieval. Runs locally; no API calls.

Implemented on plain `transformers` (BGE = BERT encoder, CLS pooling, L2-normalised),
so no extra dependency beyond torch/transformers is needed.
"""

from threading import Lock

import numpy as np

from backend import config

# BGE v1.5 retrieves best when the *query* carries this instruction and passages do not.
QUERY_PREFIX = "Represent this sentence for searching relevant passages: "
MAX_TOKENS = 256


class Embedder:
    """Vectors are L2-normalised, so inner product equals cosine similarity."""

    def __init__(self, model_name=None):
        self.name = model_name or config.EMBED_MODEL
        self._loaded = None
        self._lock = Lock()

    def _load(self):
        with self._lock:
            if self._loaded is None:
                from transformers import AutoModel, AutoTokenizer

                tokenizer = AutoTokenizer.from_pretrained(self.name)
                model = AutoModel.from_pretrained(self.name).eval()
                self._loaded = (tokenizer, model)
            return self._loaded

    def _encode(self, texts, batch_size=32):
        import torch

        tokenizer, model = self._load()
        out = []
        for start in range(0, len(texts), batch_size):
            batch = tokenizer(
                texts[start : start + batch_size],
                padding=True,
                truncation=True,
                max_length=MAX_TOKENS,
                return_tensors="pt",
            )
            with torch.inference_mode():  # per-call: grad mode is thread-local and API workers are threads
                cls = model(**batch).last_hidden_state[:, 0]
                out.append(torch.nn.functional.normalize(cls, dim=-1).numpy())
        return np.concatenate(out).astype(np.float32) if out else np.zeros((0, 0), dtype=np.float32)

    def passages(self, texts, batch_size=32):
        return self._encode(list(texts), batch_size)

    def query(self, text):
        return self._encode([QUERY_PREFIX + text])
