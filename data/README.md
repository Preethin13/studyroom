# Indexes

The running page searches the files in `processed/`. They were built on 16 December 2026 with `BAAI/bge-small-en-v1.5` (384 dimensions, cosine similarity, FAISS `IndexFlatIP`). `make index` rebuilds the two course indexes from `course/`.

| Files | What they hold |
| --- | --- |
| `processed/catalog.sqlite`, `processed/vectors.faiss` | 6.0001. 1,452 passages from captions, slide text, and problem sets. |
| `processed/catalog-18.404.sqlite`, `processed/vectors-18.404.faiss` | 18.404. 3,171 passages from captions and slide text. |
| `processed/sciq.faiss`, `processed/sciq_passages.json`, `processed/sciq_report.json` | A separate public-dataset index (SciQ, 12,241 passages). The student page does not search it. |
| `processed/slides/`, `processed/slide_vectors.npz` | Slide images and their vectors. This index is kept apart from the text search. |

`processed/progress.sqlite` is created on your machine when you use the page. It is listed in `.gitignore` and is not part of the repository.

## `raw/`

| Path | Contents |
| --- | --- |
| `raw/datasets/sciq/` | The SciQ source files used to build the public-dataset index. |
| `raw/datasets/6-0001.md` | A short note on what the 6.0001 download contains. |
| `raw/setup/`, `raw/reports/`, `raw/project_options/`, `raw/repositories/` | Notes from setting the project up. |

SciQ is the dataset from Welbl, Liu, and Gardner (2017), published by the Allen Institute for AI. It stays under its original terms. It is not used to answer course questions.
