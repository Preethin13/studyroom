# Handover prompt

Copy this into a new session to continue the project.

---

You are continuing a local course assistant in `/Users/preet/Desktop/Independent Study`.

Read `docs/PROJECT_TRUTHS_AND_REQUIREMENTS.md` first (it wins over other notes), then `README.md` (architecture, config, measured results, known limitations) and `docs/ITERATION_LOG.md`.

State: MIT 6.0001 Fall 2016. Pipeline = BGE embeddings (`BAAI/bge-small-en-v1.5`) → FAISS → cosine gate (`MIN_SIMILARITY`) → Claude writes a cited answer from the top-k passages, or the best passage is quoted when there is no `ANTHROPIC_API_KEY`. Run: `make index && make frontend && make run`. Checks: `make lint test eval`.

Rules:

- Answers come only from local files, with a citation, or a clear refusal.
- Do not claim the assistant beats GPT or Gemini at open explanation.
- Keep the three-way study: speech, slide text, and (later) slide images.
- Do not invent professor repositories; `data/raw/repositories` has no code until files are added.
- Never commit secrets (`.env`). Do not commit unless asked.
- In `backend/vectorstore.py` keep `torch` imported before `faiss` (macOS segfault).

Open items: gold score is 11/15 with the similarity gate (BM25 had 15/15); measure `NOT_SUPPORTED` with a key and consider a cross-encoder reranker. Docker image is untested.
