from backend.quiz import checkin_counts, checkins
from backend.sandbox import review_python, run_python
from backend.sciq import unique_passages
from qa.bm25 import BM25, tokenize


def test_tokenize_drops_stopwords_and_short_tokens():
    assert tokenize("What is the a recursion?") == ["recursion"]


def test_bm25_ranks_matching_document_first():
    docs = [tokenize(t) for t in ["python loops repeat code", "recursion calls itself", "tuples are immutable"]]
    bm25 = BM25(docs)
    query = tokenize("recursion")
    scores = [bm25.score(query, i) for i in range(len(docs))]
    assert scores.index(max(scores)) == 1


def test_sandbox_runs_simple_code():
    result = run_python("print(2 + 3)")
    assert result == {"ok": True, "output": "5"}


def test_sandbox_blocks_imports_and_long_code():
    assert not run_python("import os")["ok"]
    assert not run_python("x = 1\n" * 3000)["ok"]


def test_sandbox_times_out():
    result = run_python("while True: pass")
    assert not result["ok"] and "2 seconds" in result["output"]


def test_review_python_flags_missing_structure():
    notes = review_python("a.py", "print(1)")["notes"]
    assert any("function" in n for n in notes)
    assert any("comments" in n for n in notes)


def test_checkins_are_public_without_answers():
    lectures = checkin_counts()
    assert lectures
    items = checkins(lectures[0]["lecture"])
    assert items and all("correct" not in item for item in items)


def test_sandbox_blocks_escape_attempts():
    for code in [
        "import os",
        "from subprocess import run",
        "import os.path",
        "open('/etc/passwd').read()",
        "eval('1+1')",
        "().__class__.__bases__[0].__subclasses__()",
        "__import__('os')",
    ]:
        assert not run_python(code)["ok"], code


def test_sandbox_has_no_inherited_environment(monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-secret")
    assert run_python("print(1)")["output"] == "1"


def test_sandbox_reports_syntax_errors():
    assert "SyntaxError" in run_python("def (:")["output"]


def test_sciq_keeps_one_vector_per_paragraph():
        rows = [
            {"support": "Plants make sugar from sunlight."},
            {"support": "Plants   make sugar from sunlight."},
            {"support": ""},
            {"support": "Heat moves from a hot object to a cold one."},
        ]
        passages, index = unique_passages(rows)
        assert passages == [
            "Plants make sugar from sunlight.",
            "Heat moves from a hot object to a cold one.",
        ]
        assert index["Plants make sugar from sunlight."] == 0
