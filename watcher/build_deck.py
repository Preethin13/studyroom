"""Build watcher/materials.js from one public MaViLS lecture.

Source: MIT OpenCourseWare 18.404 / 6.840 Theory of Computation, Lecture 2,
Fall 2020, as released in the MaViLS dataset (PDF plus human-labeled
slide times). Videos are not included.

Earlier-slide links are not in the dataset. Two are filled in by reading
the slide wording: slide 7 says it returns to closure under union, which
slide 1 lists under "Last time"; slide 8 restates the concatenation
theorem first written on slide 3.
"""

import json
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
XLSX = ROOT / "data" / "mavils" / "ground_truth_theory_of_computation.xlsx"
OUT = ROOT / "materials.js"

# Headings taken from the PDF pages. Page 1 has no single title; "Last time"
# is the heading printed on that slide.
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

EARLIER = {7: 1, 8: 3}

NS = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}


def sheet_rows(path):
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


def ranges(rows):
    spans = {}
    start = None
    current = None
    for time, slide, *_rest in rows + [(rows[-1][0], None, "")]:
        if slide != current:
            if current is not None and current > 0 and start is not None:
                spans[current] = (round(start, 2), round(time, 2))
            current = slide
            start = time
    return spans


def main():
    rows = sheet_rows(XLSX)
    spans = ranges(rows)
    duration = round(rows[-1][0], 2)
    spoken = {}
    for _time, slide, text in rows:
        if slide > 0 and text:
            spoken.setdefault(slide, []).append(text)
    slides = []
    for number in range(1, 13):
        earlier = EARLIER.get(number)
        start, end = spans.get(number, (None, None))
        slides.append(
            {
                "id": f"s{number}",
                "title": TITLES[number],
                "image": f"data/mavils/slides/{number:02d}.png",
                "earlier": f"s{earlier}" if earlier else None,
                "start": start,
                "end": end,
                "lines": spoken.get(number, []),
            }
        )

    deck = {
        "title": "18.404 / 6.840 Lecture 2",
        "source": "MaViLS · MIT OpenCourseWare",
        "course": "Theory of Computation, Fall 2020",
        "duration": duration,
        "slides": slides,
    }
    # Scripted reading of this file. Not a recorded student.
    # Two returns to slide 7, one return to slide 6, one skip, one stay.
    sample_session = [
        {"type": "stay", "slide": "s1"},
        {"type": "go", "from": "s1", "to": "s4"},
        {"type": "go", "from": "s8", "to": "s7"},
        {"type": "go", "from": "s9", "to": "s7"},
        {"type": "go", "from": "s10", "to": "s6"},
    ]
    # Same shape on the labeled recording: one pause, one skip,
    # two rewinds onto slide 7, one rewind onto slide 8.
    sample_online = [
        {"type": "pause", "at": 140},
        {"type": "seek", "from": 500, "to": 1800},
        {"type": "seek", "from": 2300, "to": 2200},
        {"type": "seek", "from": 2600, "to": 2200},
        {"type": "seek", "from": 3200, "to": 2500},
    ]
    text = "\n".join(
        [
            "// Built by build_deck.py from the MaViLS release of MIT 18.404 / 6.840 Lecture 2.",
            "// In person, the student reads the PDF. Online, start/end come from the labeled recording.",
            "// lines are the spoken sentences MaViLS already matched to that slide.",
            "// earlier is empty unless the slide wording points at an earlier page. The sample is a script.",
            "",
            f"export const deck = {json.dumps(deck, indent=2)};",
            "",
            f"export const sampleSession = {json.dumps(sample_session, indent=2)};",
            "",
            f"export const sampleOnline = {json.dumps(sample_online, indent=2)};",
            "",
        ]
    )
    OUT.write_text(text)
    print(OUT)
    for slide in slides:
        print(slide["id"], slide["start"], slide["end"], slide["title"])


if __name__ == "__main__":
    main()
