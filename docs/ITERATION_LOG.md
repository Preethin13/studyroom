# Iteration log

## Iteration 0

Course collection and cleaning. 25 lectures, 34,581 caption lines, 2,858 speech passages, 313 slides. Week 1 deck records that this is done.

## Iteration 1

Local assistant over the course files.

- Ingestion reads speech, slides, assignments, and anything dropped in `data/raw`.
- SQLite holds the chunks. BM25 ranks them.
- FastAPI serves `/api/ask`, `/api/sources`, and `/api/eval`.
- The student page quotes a passage and cites it, or says the files do not support an answer.
- The admin page scores the gold questions three ways: speech, slides, and all files.
- Ollama and Qdrant are not running here. The quote is the answer. Image embeddings stay in the later comparison.

## Iteration 3

The active course is MIT 6.0001 Fall 2016, from the OpenCourseWare archive. Twelve lectures, captions, slides, problem sets 0–5, and the in-class questions. Quiz 1 and the final quiz are not in that archive, so the mock exam uses the in-class questions.

## Iteration 2

Course plan and practice.

- The Plan page lists each problem set and exam by the lecture where the calendar says it is due. The calendar has no month or day.
- A student can set the current lecture, see what to review before the next deadline, and mark an item done. That record stays on this computer.
- The Quiz page has two modes. Lecture check-ins are quoted from the slides and are not scored, because the slide does not mark the correct choice. Question 1 of the sample final is scored against `final_soln.pdf`, and the attempt is saved.

## Iteration 4

Traditional RAG rebuild, Claude writer, hardening.

- BM25 and the fine-tuned Flan-T5 are replaced. Retrieval is BGE embeddings (title + text) in a FAISS index with a cosine-similarity gate; answers are written by Claude from the top passages with `[n]` citations, or quoted when there is no API key.
- `evals/run_retrieval.py` keeps BM25 as a baseline. Dense: better on reworded questions (MRR 0.648 vs 0.534; 14/14 answered vs 0/14), weaker on near-verbatim rank-1 (MRR 0.915 vs 0.973) and on strict gold/starter end-to-end checks (11/15 vs 15/15, 40/48 vs 46/48). Details in the README.
- Found and fixed: faiss/torch import-order segfault on macOS; thread-local grad mode crashing embeddings in API workers.
- Sandbox: AST checks, empty environment, resource limits. Startup uses a lifespan handler. Dockerfile, `.env.example`, 32 tests, CI.
