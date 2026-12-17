"""Load one lecture into transcript passages and slide-text passages.

The spoken lines are the MaViLS labels: each sentence already has a time and
a slide. Slide text is the wording printed on each page. The PDF text layer
drops superscripts, so the page reading lives in slide_text.json.
"""

import json
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MAVILS = ROOT / "watcher" / "data" / "mavils"
XLSX = MAVILS / "ground_truth_theory_of_computation.xlsx"
SLIDE_DIR = MAVILS / "slides"
SLIDE_TEXT = Path(__file__).resolve().parent / "slide_text.json"

TITLES = {
    1: "Last time",
    2: "Problem sets",
    3: "Closure properties for regular languages",
    4: "Nondeterministic finite automata",
    5: "NFA, formal definition",
    6: "Converting NFAs to DFAs",
    7: "Return to closure properties",
    8: "Closure under concatenation",
    9: "Closure under star",
    10: "Regular expressions to NFA",
    11: "Quick review of today",
    12: "MIT OpenCourseWare terms",
}

NS = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}


def _sheet_rows(path):
    z = zipfile.ZipFile(path)
    shared = []
    root = ET.fromstring(z.read("xl/sharedStrings.xml"))
    for si in root.findall("m:si", NS):
        shared.append("".join(t.text or "" for t in si.iter("{http://schemas.openxmlformats.org/spreadsheetml/2006/main}t")))
    sheet = ET.fromstring(z.read("xl/worksheets/sheet1.xml"))
    rows = []
    for row in sheet.findall("m:sheetData/m:row", NS)[1:]:
        vals = {}
        for cell in row.findall("m:c", NS):
            col = "".join(ch for ch in cell.get("r") if ch.isalpha())
            node = cell.find("m:v", NS)
            if node is None or node.text is None:
                vals[col] = ""
                continue
            vals[col] = shared[int(node.text)] if cell.get("t") == "s" else node.text
        rows.append((float(vals["A"]), int(float(vals["B"])), (vals.get("C") or "").strip()))
    return rows


def _windows(lines, size=3, stride=2):
    if not lines:
        return []
    if len(lines) <= size:
        return [lines]
    groups = []
    start = 0
    while start < len(lines):
        group = lines[start : start + size]
        if group:
            groups.append(group)
        if start + size >= len(lines):
            break
        start += stride
    return groups


def load_corpus():
    rows = _sheet_rows(XLSX)
    spoken = {}
    for time, slide, text in rows:
        if slide > 0 and text:
            spoken.setdefault(slide, []).append((time, text))
    page_text = {int(key): value for key, value in json.loads(SLIDE_TEXT.read_text()).items()}
    slides = []
    chunks = []
    for number in range(1, 13):
        lines = spoken.get(number, [])
        start = lines[0][0] if lines else None
        end = None
        image = f"{number:02d}.png"
        slides.append(
            {
                "number": number,
                "title": TITLES[number],
                "start": start,
                "image": image,
                "image_path": str(SLIDE_DIR / image),
            }
        )
        for offset, group in enumerate(_windows(lines)):
            chunks.append(
                {
                    "id": f"t-{number}-{offset}",
                    "kind": "transcript",
                    "slide": number,
                    "start": group[0][0],
                    "end": end,
                    "text": " ".join(text for _, text in group),
                }
            )
        text = page_text.get(number, "").strip()
        if text:
            chunks.append(
                {
                    "id": f"p-{number}",
                    "kind": "slide_text",
                    "slide": number,
                    "start": start,
                    "end": end,
                    "text": text,
                }
            )
    return {
        "title": "18.404 / 6.840 Lecture 2",
        "course": "Theory of Computation, Fall 2020",
        "source": "MaViLS · MIT OpenCourseWare",
        "slides": slides,
        "chunks": chunks,
    }


def clock(seconds):
    if seconds is None:
        return None
    total = int(seconds)
    minutes, secs = divmod(total, 60)
    hours, minutes = divmod(minutes, 60)
    if hours:
        return f"{hours}:{minutes:02d}:{secs:02d}"
    return f"{minutes}:{secs:02d}"
