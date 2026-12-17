# How this project was built

A walkthrough of the engineering decisions, in the order they happened.

## 1. Starting point

A working prototype: FastAPI + React over SQLite, BM25 keyword search, a fine-tuned Flan-T5 writer, and many slide-generator scripts in the root. It had no tests, no packaging, a README describing the wrong course (18.404 instead of 6.0001), and the git repo root was `~/Desktop`.

## 2. Professional foundation

- **Own git repo** inside the project folder (`git init`), with a `.gitignore` that keeps data, model weights, the mirrored course website, secrets and generated decks out of version control (about 19 MB tracked instead of several GB).
- **`pyproject.toml`**: dependencies, optional extras, pytest and ruff configuration.
- **`Makefile`**: `setup`, `index`, `frontend`, `run`, `test`, `lint`, `eval`.
- **Tests (pytest)** that never touch the real progress database (a fixture redirects it to a temp file).
- **Ruff** for linting; **GitHub Actions** CI for lint, tests, and the frontend build.
- **README rewritten** to match reality, with a "Known limitations" section.

## 3. Claude as the answer writer

- `backend/rag/writer.py` sends the question and the retrieved passages to the Claude API through the official `anthropic` SDK.
- The system prompt restricts Claude to the numbered passages, asks for `[n]` citations, tells it to answer `NOT_SUPPORTED` when the passages don't answer, and treats passage text as untrusted (prompt-injection hygiene).
- **Secrets**: the key is read from the environment or a git-ignored `.env`; `.env.example` documents settings. It is never logged or returned by the API.
- **Graceful degradation**: no key, `WRITER=local`, an API error, a refusal or truncation all fall back to quoting the best passage with its citation.
- Unit tests use a fake client, so they need no key and cost nothing.

## 4. Replacing BM25 and Flan-T5 with a standard RAG stack

- **Embeddings**: `BAAI/bge-small-en-v1.5` run through `transformers` (CLS pooling, L2-normalised), with the BGE query instruction on queries only.
- **Vector index**: FAISS `IndexFlatIP` (exact cosine) over the 1,452 chunks, persisted to disk with a fingerprint of model name and chunk text so it rebuilds automatically when either changes.
- **Gate**: answer only when the best passage's cosine similarity is at least 0.65. I chose the threshold from data: answerable questions scored 0.674 or higher, off-topic ones 0.608 or lower.
- **Title-prefixed chunks**: embedding "title + text" measurably improved reworded-question retrieval.
- **Evaluation first, claims second**: `evals/run_retrieval.py` compares dense retrieval to the old BM25 baseline on near-verbatim questions (48) and on 14 hand-written paraphrases. Dense wins on reworded questions (answers 14/14 vs 0/14) and loses some precision on near-verbatim rank-1 and on the strict gold set (11/15 vs 15/15). I recorded that honestly in the README rather than retuning the checks.
- I tried a hybrid (BM25 + LSA via reciprocal rank fusion) first. It helped on paraphrases and cost a little on verbatim questions, and it was replaced when you asked for ML models instead of BM25.

## 5. Bugs found by running things, not by reading

- `sentence-transformers` pulled in a `scipy` binary that will not load on this macOS version, so I removed it and used plain `transformers`.
- Importing `faiss` before `torch` segfaults on macOS. Fixed by enforcing import order in `backend/vectorstore.py` with an `isort: off` block.
- `torch.set_grad_enabled(False)` is thread-local, but FastAPI runs endpoints on worker threads, so embedding crashed under the API. Fixed with `torch.inference_mode()` per call, plus a regression test that embeds from a worker thread.

## 6. Hardening

- The code sandbox now checks the syntax tree (blocked imports, `open`/`eval`/`exec`, dunder attributes), runs with an empty environment (the API key cannot leak into it), and applies CPU/file/process limits. It is defence in depth, not a security boundary.
- Deprecated `on_event` startup replaced with a FastAPI lifespan handler that warms the embedding model.
- A `Dockerfile` bakes the embedding model into the image and runs as a non-root user.

## 7. Finishing

Built the frontend, ran the real app, asked a reworded question in the browser, moved root clutter into `scripts/` and `reports/`, and rewrote the handover document.

## What is not done

- Gold score is 11/15 under the similarity gate; Claude's `NOT_SUPPORTED` behaviour is untested without an API key.
- A cross-encoder reranker would likely help ranking but needs another model download.
- Docker image and GitHub CI were not run.
