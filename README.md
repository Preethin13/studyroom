# Studyroom

Repository: https://github.com/Preethin13/studyroom

Studyroom is a local course assistant for two MIT OpenCourseWare classes. It answers from the lecture files in this repository, cites the lecture, and says so when those files do not support a question.

- **6.0001**, Introduction to Computer Science and Programming in Python, Fall 2016 (Ana Bell, Eric Grimson, and John Guttag). 1,452 passages from captions, slide text, and problem sets.
- **18.404 / 6.840**, Theory of Computation, Fall 2020 (Michael Sipser). 3,171 passages from captions and slide text.

The study question is whether a meaning search can find the right passage when the student does not copy the lecture, compared with a word-search baseline. Slide images are kept in a separate index.

## What is in this repository

The lecture text, the slides, the assignments, and the search indexes are included, so the page can run without rebuilding them.

| Included | Left out, on purpose |
| --- | --- |
| Captions and cleaned passages for both courses | Lecture videos (several gigabytes; download them from OpenCourseWare) |
| 18.404 lecture slides as PDF, plus a slide-image index | The PowerPoint originals and the mirrored course websites |
| Problem sets and the weekly plans | An API key. Copy `.env.example` to `.env` |
| SQLite catalogs and FAISS indexes for both courses, and a separate SciQ index | Local study progress. The page creates `data/processed/progress.sqlite` on your machine |

The indexes were built on 16 December 2026. `make index` rebuilds them. `course/README.md` says where each course file came from, and `data/README.md` names each index.

The lecture files are MIT OpenCourseWare materials and stay under the [Creative Commons Attribution-NonCommercial-ShareAlike 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/) license OCW published them with. Studyroom's code is separate from that license.

- [6.0001, Fall 2016](https://ocw.mit.edu/courses/6-0001-introduction-to-computer-science-and-programming-in-python-fall-2016/)
- [18.404 / 6.840, Fall 2020](https://ocw.mit.edu/courses/18-404j-theory-of-computation-fall-2020/)

`docs/PROJECT_TRUTHS_AND_REQUIREMENTS.md` is the source of truth for scope. `docs/ITERATION_LOG.md` records each iteration.

## Pipeline

```
question ──embed (BGE)──▶ FAISS top-k ──similarity gate──▶ Claude writes a cited answer
                              │               │                    │
                       SQLite chunks     below threshold      no API key / error
                       (speech, slides,   → "files do not     → quote the best passage
                        PDFs, notes)        support that"        with its citation
```

| Stage | Technology |
| --- | --- |
| Embeddings | `BAAI/bge-small-en-v1.5` (local, 384-dim, via `transformers`) |
| Vector index | FAISS `IndexFlatIP` (exact cosine), persisted in `data/processed/` |
| Answer LLM | Claude API (`claude-opus-5-5` by default), passage-only prompt with `[n]` citations |
| API / UI | FastAPI + React (Vite) |
| Chunk store | SQLite |

## Quick start

```bash
make setup     # venv, Python deps, npm install
make frontend  # build the React app
make run       # http://127.0.0.1:8790  (the indexes are already in data/processed)
```

To turn on Claude answers, copy `.env.example` to `.env` and set `ANTHROPIC_API_KEY` (git-ignored). Without a key the assistant still works and quotes the best retrieved passage. `WRITER=local` guarantees nothing leaves this computer; with a key set, only the question and the retrieved passages are sent to Anthropic.

## Configuration (env or `.env`)

| Variable | Default | Meaning |
| --- | --- | --- |
| `ANTHROPIC_API_KEY` | – | Enables the Claude writer |
| `WRITER` | `auto` | `auto` (Claude if key), `claude`, `local` (never call the cloud) |
| `ANTHROPIC_MODEL` / `ANTHROPIC_EFFORT` | `claude-opus-5-5` / `low` | Cheaper: `claude-haiku-5-5` |
| `EMBED_MODEL` | `BAAI/bge-small-en-v1.5` | Changing it rebuilds the index automatically |
| `MIN_SIMILARITY` | `0.65` | Best-passage cosine required before answering |
| `TOP_K` | `4` | Passages given to Claude |

## Development

```bash
make test      # pytest (model-dependent tests skip if the catalog isn't built)
make lint      # ruff
make eval      # dense retrieval vs. the old BM25 baseline
```

CI runs lint, tests and the frontend build. A `Dockerfile` is provided (bakes in the embedding model; pass the API key at runtime).

## Retrieval results

`make eval` reports MRR and recall@k. A hit means a top-k chunk from the right lecture contains the expected phrase.

| Question set | Metric | BM25 baseline | Dense (BGE + FAISS) |
| --- | --- | --- | --- |
| `starter` (48, near-verbatim) | MRR / recall@1 / recall@5 | 0.973 / 0.958 / 1.0 | 0.915 / 0.854 / 1.0 |
| `paraphrase` (14, reworded) | MRR / recall@1 / recall@5 | 0.534 / 0.357 / 0.786 | 0.648 / 0.500 / 0.857 |

End to end (retrieval + similarity gate only, no LLM):

| Check | BM25 + word-overlap gate | Dense + similarity gate |
| --- | --- | --- |
| Gold (15 scope checks) | 15/15 | 11/15 |
| Starter (48) | 46/48 | 40/48 |
| 14 reworded questions answered | 0/14 | 14/14 |
| 5 off-topic questions refused | 5/5 | 5/5 |

Dense retrieval answers reworded questions that the lexical system refused outright, and always has the right chunk in the top 5 on the verbatim set. It is weaker at *rank 1* on near-verbatim questions, and a similarity score cannot tell "on topic" from "answers the question": the four gold failures are scoped refusals (e.g. asking the speech index which language the course uses returns an on-topic lecture) and one ranking miss ("When is problem set 0 due?" favours a lecture over the report). With Claude enabled, the passage-only prompt answers `NOT_SUPPORTED` in those cases, but that path needs an API key and has not been measured. The paraphrase set is small and hand-written; treat it as indicative.

## Layout

| Path | Role |
| --- | --- |
| `backend/` | FastAPI app, plan/quiz/coach/sandbox |
| `backend/rag/` | The pipeline: BGE + FAISS retrieval, then Claude when an API key is set |
| `frontend/` | React student and admin pages |
| `ingestion/` | `build_index` (chunks → SQLite), `build_vectors` (chunks → FAISS), `build_sciq` (public SciQ set) |
| `qa/` | Earlier lexical study app and BM25 (kept as the evaluation baseline and for the image comparison) |
| `evals/` | Gold, starter and paraphrase questions; retrieval comparison |
| `training/` | Archived: Flan-T5 fine-tune from an earlier iteration; no longer used |
| `course/6.0001/` | Captions and problem sets for the Python course, already cleaned into passages |
| `course/18.404/` | Captions, slides, and assignments for Theory of Computation |
| `data/processed/` | SQLite catalogs and FAISS indexes the page searches. One index per course |

SciQ (Welbl, Liu, and Gardner, 2017, Allen Institute for AI) is a second, public dataset. Its textbook paragraphs are stored as their own BGE vectors and searched with cosine similarity in FAISS. The score is saved by `make sciq`. The student page does not show it. Students choose 6.0001 or 18.404, and questions stay inside the course they picked.

## Known limitations

- Similarity gating is coarse (see above). A cross-encoder reranker, or measuring `NOT_SUPPORTED` on a larger gold set, are the next steps; both need a further model download or an API key.
- Without an API key the answer is the best passage verbatim, which can be a raw slide or transcript excerpt.
- The code sandbox (`backend/sandbox.py`) uses an AST check, an empty environment and resource limits. It is defence in depth, **not** a security boundary; keep the server on `127.0.0.1` (the Docker image binds `0.0.0.0`, so don't publish it).
- `torch` must be imported before `faiss` (macOS OpenMP segfault); `backend/vectorstore.py` enforces this. Don't reorder those imports.
