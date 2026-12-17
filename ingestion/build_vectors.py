"""Embed every catalog chunk and write the FAISS index (run after ingestion.build_index).

    .venv/bin/python -m ingestion.build_vectors

The first run downloads the embedding model (BAAI/bge-small-en-v1.5, ~130 MB) from Hugging Face.
"""

import sqlite3

from backend.ask import DB_PATH, embed_text
from backend.embed import Embedder
from backend.vectorstore import VectorStore


def main():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    texts = [embed_text(dict(row)) for row in conn.execute("SELECT * FROM chunks ORDER BY id")]
    conn.close()
    embedder = Embedder()
    store = VectorStore.build(texts, embedder)
    store.save(embedder.name, texts)
    print(f"Indexed {len(texts)} chunks with {embedder.name}")


if __name__ == "__main__":
    main()
