"""Retrieval and answer-writer tests that need no model download or API key."""

from types import SimpleNamespace

import numpy as np
import pytest

from backend.rag import writer as llm
from backend.vectorstore import VectorStore


class FakeEmbedder:
    """Deterministic bag-of-words hashing embedder, so tests do not load the real model."""

    name = "fake"
    DIM = 64

    def _vec(self, text):
        vec = np.zeros(self.DIM, dtype=np.float32)
        for word in text.lower().split():
            vec[hash(word) % self.DIM] += 1.0
        return vec / (np.linalg.norm(vec) + 1e-9)

    def passages(self, texts):
        return np.stack([self._vec(t) for t in texts])

    def query(self, text):
        return self._vec(text)[None, :]


TEXTS = ["recursion needs a base case", "tuples are immutable sequences", "merge sort splits the list"]


def test_vectorstore_search_and_scope_filter():
    emb = FakeEmbedder()
    store = VectorStore.build(TEXTS, emb)
    hits = store.search(emb.query("what is the base case of recursion"), 3)
    assert hits[0][0] == 0 and hits[0][1] > hits[1][1]
    assert [i for i, _ in store.search(emb.query("recursion base case"), 3, allowed={1, 2})][0] in (1, 2)
    assert store.search(emb.query("x"), 3, allowed=set()) == []


def test_vectorstore_persistence_detects_stale_index(tmp_path):
    emb = FakeEmbedder()
    paths = {"index_path": tmp_path / "v.faiss", "meta_path": tmp_path / "v.json"}
    VectorStore.build(TEXTS, emb).save("fake", TEXTS, **paths)
    saved = __import__("json").loads(paths["meta_path"].read_text())
    assert saved["dimension"] == FakeEmbedder.DIM and saved["metric"] == "cosine"
    assert VectorStore.load("fake", TEXTS, **paths) is not None
    assert VectorStore.load("fake", TEXTS + ["new chunk"], **paths) is None
    assert VectorStore.load("other-model", TEXTS, **paths) is None
    assert VectorStore.load("fake", TEXTS, tmp_path / "missing", tmp_path / "missing.json") is None


def _resp(text, stop="end_turn"):
    return SimpleNamespace(stop_reason=stop, content=[SimpleNamespace(type="text", text=text)])


class FakeClient:
    def __init__(self, response=None, error=None):
        self.calls = []
        self.messages = SimpleNamespace(create=self._create)
        self._response, self._error = response, error

    def _create(self, **kwargs):
        self.calls.append(kwargs)
        if self._error:
            raise self._error
        return self._response


CONTEXTS = [
    {"text": "A base case stops recursion.", "citation": {"title": "Lecture 6 speech"}},
    {"text": "Tuples are immutable.", "citation": {"title": "Lecture 5 slide 3"}},
]


@pytest.fixture
def fake(monkeypatch):
    def install(**kw):
        client = FakeClient(**kw)
        monkeypatch.setattr(llm, "_get_client", lambda: client)
        return client

    return install


def test_answer_cites_passages_and_strips_markers(fake):
    client = fake(response=_resp("The base case stops the recursion [1]."))
    text, cited = llm.write_answer("What stops recursion?", CONTEXTS)
    assert text == "The base case stops the recursion."
    assert [c["citation"]["title"] for c in cited] == ["Lecture 6 speech"]
    call = client.calls[0]
    assert "[1] (Lecture 6 speech)" in call["messages"][0]["content"]
    assert "ONLY the numbered passages" in call["system"]
    assert "temperature" not in call and "budget_tokens" not in call


def test_answer_without_markers_cites_top_passage(fake):
    fake(response=_resp("Recursion needs a base case."))
    assert llm.write_answer("q", CONTEXTS)[1] == CONTEXTS[:1]


@pytest.mark.parametrize("response", [_resp("NOT_SUPPORTED"), _resp("x", "refusal"), _resp("")])
def test_declines_return_empty(fake, response):
    fake(response=response)
    assert llm.write_answer("q", CONTEXTS) == ("", [])


def test_api_errors_degrade_to_empty(fake):
    fake(error=RuntimeError("boom"))
    assert llm.write_answer("q", CONTEXTS) == ("", [])


def test_no_contexts_makes_no_call(fake):
    client = fake(response=_resp("x"))
    assert llm.write_answer("q", []) == ("", [])
    assert client.calls == []


def test_writer_modes(monkeypatch):
    monkeypatch.setattr(llm.config, "WRITER", "local")
    monkeypatch.setenv("ANTHROPIC_API_KEY", "k")
    assert not llm.enabled()
    monkeypatch.setattr(llm.config, "WRITER", "auto")
    assert llm.enabled()
    monkeypatch.delenv("ANTHROPIC_API_KEY")
    assert not llm.enabled()


def test_env_loader_does_not_override(tmp_path, monkeypatch):
    import os

    from backend import config

    env = tmp_path / ".env"
    env.write_text("# c\nFOO_X=1\nBAR_X='two'\n")
    monkeypatch.setenv("FOO_X", "keep")
    monkeypatch.delenv("BAR_X", raising=False)
    config.load_env(env)
    assert os.environ["FOO_X"] == "keep" and os.environ["BAR_X"] == "two"
    monkeypatch.delenv("BAR_X")
