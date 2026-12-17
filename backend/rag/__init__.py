"""Retrieval-augmented generation for this course.

Retrieval algorithm
    Embed the question with BAAI/bge-small-en-v1.5 (CLS pooling, L2-normalised).
    Rank course chunks with a FAISS inner-product index, which is cosine similarity.
    Abstain when the best score is below MIN_SIMILARITY.

Language model
    When ANTHROPIC_API_KEY is set, Claude writes a short answer from those passages only.
    With no key, or WRITER=local, the answer is the best passage, still cited.
"""

from backend import config
from backend.rag import writer
from backend.vectorstore import describe


def status():
    vectors = describe() or {}
    return {
        "retrieval": vectors.get("model") or config.EMBED_MODEL,
        "index": "faiss-cosine",
        "vectors": vectors.get("count"),
        "dimension": vectors.get("dimension"),
        "metric": vectors.get("metric", "cosine"),
        "writer": writer.label() if writer.enabled() else "quoted passage",
        "api_key": writer.configured(),
    }


def render(question, reply):
    """Replace a retrieved passage with Claude's answer when the API key is set."""
    contexts = reply.pop("contexts", [])
    if not writer.enabled():
        return reply
    text, cited = writer.write_answer(question, contexts)
    if not text:
        return reply
    reply["passage"] = reply.get("answer") or ""
    reply["answer"] = text
    reply["citation"] = cited[0]["citation"]
    reply["sources"] = [c["citation"] for c in cited]
    reply["model"] = writer.label()
    return reply
