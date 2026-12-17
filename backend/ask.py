"""Retrieve course passages with a dense embedding model and refuse when the files do not support an answer."""

import json
import logging
import re
import sqlite3
from pathlib import Path

from backend import config
from backend.embed import Embedder
from backend.vectorstore import VectorStore

log = logging.getLogger(__name__)

ROOT = Path(__file__).resolve().parents[1]
DB_PATH = ROOT / "data" / "processed" / "catalog.sqlite"
GOLD_PATH = ROOT / "evals" / "gold.json"
STARTER_PATH = ROOT / "evals" / "starter.json"

SCOPES = {
    "speech": {"speech"},
    "slides": {"slide"},
    "all": None,
}


FRAME = {"slide", "slides", "say", "says", "said", "slid"}

GENERAL = {
    "function": "A function is a named block of code. It takes inputs, does one job, and can hand back a result. You call it by name instead of writing the same steps again.",
    "loop": "A loop repeats a block of code while a condition holds, or once for each item in a collection.",
    "variable": "A variable is a name for a value the program can use and later change.",
    "list": "A list is an ordered collection of values, kept in one name.",
    "string": "A string is a piece of text.",
    "recursion": "Recursion is a function that calls itself on a smaller version of the same problem, until it reaches a simple case.",
    "dictionary": "A dictionary stores values under keys, so you can look a value up by its key.",
    "class": "A class is a blueprint for objects that keep data and the functions that work on that data.",
    "tuple": "A tuple is an ordered group of values that is not meant to be changed.",
    "debug": "Debugging is finding why a program does not do what you expect, and fixing that cause.",
}


def tokenize(text):
    return [tok for tok in re.findall(r"[a-z0-9]+", (text or "").lower()) if len(tok) > 1]


def _focus(question, scope):
    if scope != "slides":
        return question
    kept = [token for token in tokenize(question) if stem(token) not in FRAME]
    return " ".join(kept) or question


def course_note(question):
    for token in stems(_focus(question, "slides")):
        if token in GENERAL:
            return GENERAL[token]
    return ""


def general_note(question):
    known = course_note(question)
    if known:
        return known
    topic = _focus(question, "slides").strip()
    if not topic:
        return ""
    return (
        topic.capitalize()
        + " is not a term these slides define. Use its ordinary meaning, separate from this course."
    )


def stem(token):
    for suffix in ("ing", "tion", "ion", "ed", "es", "s"):
        if len(token) > len(suffix) + 3 and token.endswith(suffix):
            return token[: -len(suffix)]
    return token


def stems(text):
    return [stem(token) for token in tokenize(text)]


def clock(seconds):
    if seconds is None:
        return None
    total = int(seconds)
    hours, rem = divmod(total, 3600)
    minutes, secs = divmod(rem, 60)
    if hours:
        return f"{hours}:{minutes:02d}:{secs:02d}"
    return f"{minutes}:{secs:02d}"


def embed_text(row):
    """What gets embedded for a chunk: its title gives the model context (e.g. 'Problem set 0')."""
    return f"{row['title']}\n{row['text']}"


class Catalog:
    """Chunks in SQLite, their embeddings in a FAISS index. Row i of the table is vector i."""

    def __init__(self, embedder=None, store=None, db_path=None, index_path=None, meta_path=None):
        db_path = Path(db_path) if db_path else DB_PATH
        if not db_path.exists():
            raise FileNotFoundError(f"Missing index at {db_path}. Run ingestion.build_index.")
        conn = sqlite3.connect(db_path)
        conn.row_factory = sqlite3.Row
        self.rows = [dict(row) for row in conn.execute("SELECT * FROM chunks ORDER BY id")]
        conn.close()
        self.embedder = embedder or Embedder()
        texts = [embed_text(row) for row in self.rows]
        if store is not None:
            self.store = store
        elif index_path:
            self.store = VectorStore.load(self.embedder.name, texts, Path(index_path), Path(meta_path))
            if self.store is None:
                log.info("Building the vector index for %d chunks (one time)...", len(texts))
                self.store = VectorStore.build(texts, self.embedder)
                self.store.save(self.embedder.name, texts, Path(index_path), Path(meta_path))
        else:
            self.store = VectorStore.load(self.embedder.name, texts)
            if self.store is None:
                log.info("Building the vector index for %d chunks (one time)...", len(texts))
                self.store = VectorStore.build(texts, self.embedder)
                self.store.save(self.embedder.name, texts)
        self.positions = {
            scope: None if kinds is None else {i for i, r in enumerate(self.rows) if r["source_type"] in kinds}
            for scope, kinds in SCOPES.items()
        }
        self.positions["related"] = {i for i, r in enumerate(self.rows) if r["source_type"] != "slide"}

    def counts(self):
        counts = {}
        for row in self.rows:
            counts[row["source_type"]] = counts.get(row["source_type"], 0) + 1
        return counts

    def _search(self, text, scope):
        vector = self.embedder.query(text)
        return self.store.search(vector, config.TOP_K, allowed=self.positions[scope])

    def _reply(self, hits, scope):
        best_at, best_score = hits[0]
        row = self.rows[best_at]
        contexts = [
            {"text": _clean(self.rows[at]["text"], 1200), "citation": _citation(self.rows[at])}
            for at, score in hits
            if score >= config.MIN_SIMILARITY
        ]
        return {
            "supported": True,
            "answer": _excerpt(row["text"]),
            "citation": _citation(row),
            "scope": scope,
            "score": round(best_score, 3),
            "contexts": contexts,
        }

    def ask(self, question, scope="all"):
        question = (question or "").strip()
        if scope not in SCOPES:
            scope = "all"
        if not question:
            return _refuse("Type a question about the course files.")
        text = _focus(question, scope)
        if not tokenize(text):
            return _refuse("The course files do not support an answer to that.")
        hits = self._search(text, scope)
        if not hits or hits[0][1] < config.MIN_SIMILARITY:
            return _refuse("The course files do not support an answer to that.")
        return self._reply(hits, scope)

    def related(self, question):
        focused = _focus(question, "slides")
        speech = self.ask(focused, "speech")
        if speech["supported"]:
            return speech
        hits = self._search(focused, "related")
        if not hits or hits[0][1] < config.MIN_SIMILARITY:
            return None
        return self._reply(hits, "all")

    def evaluate(self):
        gold = json.loads(GOLD_PATH.read_text())
        results = []
        for item in gold:
            for scope in ("speech", "slides", "all"):
                got = self.ask(item["question"], scope)
                results.append(
                    {
                        "id": item["id"],
                        "question": item["question"],
                        "scope": scope,
                        "expect": item["scopes"][scope]["expect"],
                        "ok": _matches(item, scope, got),
                        "supported": got["supported"],
                        "citation": got.get("citation"),
                    }
                )
        summary = {}
        for scope in ("speech", "slides", "all"):
            rows = [row for row in results if row["scope"] == scope]
            summary[scope] = {
                "correct": sum(1 for row in rows if row["ok"]),
                "total": len(rows),
            }
        return {"summary": summary, "results": results}

    def evaluate_starter(self):
        items = json.loads(STARTER_PATH.read_text())
        results = []
        for item in items:
            got = self.ask(item["question"], "all")
            citation = got.get("citation") or {}
            blob = " ".join(
                str(part or "")
                for part in (got.get("answer"), citation.get("title"), citation.get("lecture"))
            ).lower()
            ok = (
                got["supported"]
                and citation.get("lecture") == item["lecture"]
                and item["phrase"].lower() in blob
            )
            results.append(
                {
                    "id": item["id"],
                    "question": item["question"],
                    "ok": ok,
                }
            )
        return {
            "correct": sum(1 for row in results if row["ok"]),
            "total": len(results),
            "results": results,
        }


def _matches(item, scope, got):
    rule = item["scopes"][scope]
    if rule["expect"] == "refuse":
        return not got["supported"]
    if not got["supported"]:
        return False
    citation = got["citation"] or {}
    blob = " ".join(
        str(part or "")
        for part in (
            got.get("answer"),
            citation.get("title"),
            citation.get("source_type"),
            citation.get("lecture"),
        )
    ).lower()
    if rule.get("source_type") and citation.get("source_type") != rule["source_type"]:
        return False
    if rule.get("lecture") and citation.get("lecture") != rule["lecture"]:
        return False
    return any(phrase.lower() in blob for phrase in rule.get("any_of", []))


def _refuse(message):
    return {"supported": False, "answer": message, "citation": None, "scope": None, "score": 0}


def _clean(text, limit):
    text = re.sub(r"(?m)^#+\s*", "", text)
    text = re.sub(r"[^\x20-\x7e]", " ", text)
    text = " ".join(text.split())
    if len(text) <= limit:
        return text
    return text[:limit].rsplit(" ", 1)[0] + "…"


def _excerpt(text):
    return _clean(text, 420)


def _citation(row):
    return {
        "source_type": row["source_type"],
        "title": row["title"],
        "lecture": row["lecture"],
        "slide": row["slide"],
        "start": clock(row["start"]),
        "end": clock(row["end"]),
        "page": row["page"],
        "path": row["path"],
    }
