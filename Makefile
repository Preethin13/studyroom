PY ?= .venv/bin/python

.PHONY: setup index run test lint format frontend eval eval-claude sciq

setup:  ## create venv and install runtime + dev dependencies
	python3 -m venv .venv
	$(PY) -m pip install -e ".[dev]"
	cd frontend && npm install

index:  ## rebuild the catalog, then embed it (downloads the embedding model once)
	$(PY) -m ingestion.build_index
	$(PY) -m ingestion.build_vectors

frontend:  ## build the React app into frontend/dist
	cd frontend && npm run build

run:  ## serve API + UI at http://127.0.0.1:8790
	$(PY) run_assistant.py

eval:  ## compare dense retrieval with the BM25 baseline
	$(PY) -m evals.run_retrieval

eval-claude:  ## full pipeline on the gold set (needs ANTHROPIC_API_KEY; spends a few cents)
	$(PY) -m evals.run_generation

sciq:  ## embed the public SciQ set and score dense retrieval on its test questions
	$(PY) -m ingestion.build_sciq

test:
	$(PY) -m pytest

lint:
	$(PY) -m ruff check .

format:
	$(PY) -m ruff check --fix . && $(PY) -m ruff format .
