# Setup

Run these commands from the Independent Study project folder. They are the only start commands this note contains.

Rebuild the index after adding a paper, report, dataset note, or repository:

.venv/bin/python -m ingestion.build_index

Start the local assistant:

.venv/bin/python -m uvicorn backend.main:app --host 127.0.0.1 --port 8790

Then open http://127.0.0.1:8790

The assistant reads files on this computer. It does not call GPT or Gemini.
