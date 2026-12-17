# Project truths and requirements

This file is the source of truth for scope. If a later note disagrees with it, this file wins.

## What this project is

A local assistant for one course: MIT 6.0001 Introduction to Computer Science and Programming in Python, Fall 2016 (Ana Bell, Eric Grimson, and John Guttag). The files come from the OpenCourseWare archive `6.0001-fall-2016`. The earlier 18.404 collection is still on disk and is not the index.

The study question does not change: do slide images improve retrieval over lecture speech and slide text? That comparison is still the contribution. This iteration adds the assistant the course files can already support.

## What the assistant must do

- Answer only from files on this computer.
- Cite the file it used. A speech hit cites the lecture and the time. A slide hit cites the lecture and the slide number. A paper, assignment, dataset note, setup note, report, or repository note cites that file.
- Say, in plain words, when the files do not support an answer.
- Cover these materials: lecture speech, slide text, assignments, papers placed in `data/raw/papers`, dataset notes, setup notes, reports, project options, and professor repositories when those files are actually present.
- Keep a fixed set of gold questions and show the score in the admin view.
- Slide pictures are a separate check. CLIP ranks the slide image. That score is not mixed into the text retrieval score.

## What it must not claim

- It is not a general tutor. A hosted model is better at open explanation. Here that model may only rewrite retrieved course passages.
- It does not browse the web. Retrieval stays on this computer: BAAI/bge-small-en-v1.5 embeddings and a FAISS cosine index over the SQLite chunks.
- When `ANTHROPIC_API_KEY` is set and `WRITER` is not `local`, the question and the retrieved passages are sent to Claude (`claude-opus-5-5` unless `ANTHROPIC_MODEL` says otherwise). The key is read from the environment or `.env` and is never logged or returned.
- With no key, or `WRITER=local`, nothing leaves this computer and the answer is the retrieved passage.
- Slide-image vectors are a separate CLIP index. They are not the text index.

## Materials on disk

- `course/18.404/`: 25 lecture videos, captions, slides, and assignments. Lecture 13 is the midterm and has no recording.
- `course/18.404/processed/`: cleaned speech passages and slide text.
- `data/raw/`: papers, dataset notes, setup notes, reports, project options, and the repository folder. The repository folder has no starter repo yet.
- `data/processed/catalog.sqlite`: the searchable index. Rebuild it after adding files.
