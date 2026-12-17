"""Build the local SQLite catalog from course files and data/raw."""

import json
import sqlite3
from pathlib import Path

from pypdf import PdfReader

ROOT = Path(__file__).resolve().parents[1]
PROCESSED = ROOT / "course" / "6.0001" / "processed"
ASSIGNMENTS = ROOT / "course" / "6.0001" / "assignments"
RAW = ROOT / "data" / "raw"
DB_PATH = ROOT / "data" / "processed" / "catalog.sqlite"

PAPER_NAMES = {
    "EJ1481042.pdf": "Hanshaw, Wicker, and Denlinger 2025, AI course assistants",
}

KIND_DIRS = {
    "paper": RAW / "papers",
    "dataset": RAW / "datasets",
    "setup": RAW / "setup",
    "repository": RAW / "repositories",
    "report": RAW / "reports",
    "project_option": RAW / "project_options",
}


def _pages(path):
    reader = PdfReader(str(path))
    pages = []
    for number, page in enumerate(reader.pages, start=1):
        text = " ".join((page.extract_text() or "").split())
        if len(text) >= 40:
            pages.append((number, text))
    return pages


def _add(rows, source_type, title, path, text, lecture=None, slide=None, start=None, end=None, page=None):
    text = " ".join((text or "").split())
    if len(text) < 8:
        return
    rows.append(
        {
            "source_type": source_type,
            "title": title,
            "path": str(path),
            "lecture": lecture,
            "slide": slide,
            "start": start,
            "end": end,
            "page": page,
            "text": text,
        }
    )


def collect():
    rows = []
    for path in sorted(PROCESSED.glob("lec*.json")):
        lecture = json.loads(path.read_text())
        number = lecture["number"]
        for passage in lecture["passages"]:
            _add(
                rows,
                "speech",
                f"Lecture {number} speech",
                path,
                passage["text"],
                lecture=number,
                start=passage["start"],
                end=passage["end"],
            )
        for slide in lecture["slides"]:
            _add(
                rows,
                "slide",
                f"Lecture {number} slide {slide['number']}",
                lecture.get("slides_file") or path,
                slide["text"],
                lecture=number,
                slide=slide["number"],
            )
        for snippet in lecture.get("code") or []:
            _add(
                rows,
                "code",
                f"Lecture {number} code {snippet['file']}",
                path,
                snippet["text"],
                lecture=number,
            )
    for path in sorted(ASSIGNMENTS.glob("*.pdf")):
        for page, text in _pages(path):
            _add(
                rows,
                "assignment",
                path.stem,
                path,
                text,
                page=page,
            )
    for kind, folder in KIND_DIRS.items():
        if not folder.exists():
            continue
        for path in sorted(folder.rglob("*")):
            if not path.is_file() or path.name.startswith("."):
                continue
            if path.suffix.lower() == ".pdf":
                title = PAPER_NAMES.get(path.name, path.stem)
                for page, text in _pages(path):
                    _add(rows, kind, title, path, text, page=page)
            elif path.suffix.lower() in {".md", ".txt"}:
                _add(rows, kind, path.stem, path, path.read_text())
    return rows


def build():
    rows = collect()
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    if DB_PATH.exists():
        DB_PATH.unlink()
    conn = sqlite3.connect(DB_PATH)
    conn.execute(
        """
        CREATE TABLE chunks (
            id INTEGER PRIMARY KEY,
            source_type TEXT NOT NULL,
            title TEXT NOT NULL,
            path TEXT NOT NULL,
            lecture INTEGER,
            slide INTEGER,
            start REAL,
            end REAL,
            page INTEGER,
            text TEXT NOT NULL
        )
        """
    )
    conn.executemany(
        """
        INSERT INTO chunks (
            source_type, title, path, lecture, slide, start, end, page, text
        ) VALUES (
            :source_type, :title, :path, :lecture, :slide, :start, :end, :page, :text
        )
        """,
        rows,
    )
    conn.commit()
    conn.close()
    counts = {}
    for row in rows:
        counts[row["source_type"]] = counts.get(row["source_type"], 0) + 1
    print(f"chunks {len(rows)} -> {DB_PATH}")
    for kind in sorted(counts):
        print(f"  {kind}: {counts[kind]}")


if __name__ == "__main__":
    build()
