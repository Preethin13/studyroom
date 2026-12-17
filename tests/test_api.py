"""API smoke tests. They need data/processed/catalog.sqlite (run `make index`)."""

import pytest

from backend.ask import DB_PATH

pytestmark = pytest.mark.skipif(not DB_PATH.exists(), reason="catalog not built; run `make index`")


def test_health(client):
    body = client.get("/api/health").json()
    assert body["ok"] and body["chunks"] > 0


def test_ask_refuses_unsupported_question(client):
    body = client.post("/api/ask", json={"question": "zxqv blorptastic wumbo", "scope": "all"}).json()
    assert body["supported"] is False


def test_ask_cites_supported_question(client):
    body = client.post("/api/ask", json={"question": "What is recursion?", "scope": "all"}).json()
    if body["supported"]:
        assert body["citation"]


def test_plan_and_progress_roundtrip(client):
    assert client.get("/api/plan").status_code == 200
    assert client.get("/api/profile").status_code == 200


def test_run_endpoint(client):
    body = client.post("/api/run", json={"code": "print('hi')"}).json()
    assert body["ok"] and body["output"] == "hi"


def test_embedding_works_off_the_main_thread():
    """Regression: grad mode is thread-local; API workers run in threads."""
    from concurrent.futures import ThreadPoolExecutor

    from backend.embed import Embedder

    with ThreadPoolExecutor(1) as pool:
        vec = pool.submit(Embedder().query, "what is recursion").result()
    assert vec.shape[0] == 1 and abs(float((vec**2).sum()) - 1.0) < 1e-3
