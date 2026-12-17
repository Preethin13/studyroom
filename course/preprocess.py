"""Turn the collected 18.404 files into one cleaned record per lecture.

Captions become timed spoken lines, then short passages.
Slide decks become the words printed on each page.
"""

import json
import re
import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parent / "18.404"
OUT = ROOT / "processed"
A_T = "{http://schemas.openxmlformats.org/drawingml/2006/main}t"
A_P = "{http://schemas.openxmlformats.org/drawingml/2006/main}p"

NUMBERS = [n for n in range(1, 27) if n != 13]


def clock_to_seconds(value):
    value = value.strip().replace(".", ",")
    hms, ms = value.split(",")
    hours, minutes, seconds = [int(part) for part in hms.split(":")]
    return hours * 3600 + minutes * 60 + seconds + int(ms) / 1000


def parse_srt(path):
    text = path.read_text(encoding="utf-8", errors="replace").replace("\r\n", "\n").replace("\r", "\n")
    cues = []
    for block in re.split(r"\n\s*\n", text.strip()):
        lines = [line.strip() for line in block.splitlines()]
        time_at = next((i for i, line in enumerate(lines) if "-->" in line), None)
        if time_at is None:
            continue
        start_raw, end_raw = [part.strip() for part in lines[time_at].split("-->")]
        spoken = " ".join(line for line in lines[time_at + 1 :] if line)
        spoken = re.sub(r"\s+", " ", spoken).strip()
        spoken = re.sub(r"^MICHAEL SIPSER:\s*", "", spoken, flags=re.I)
        if not spoken:
            continue
        cues.append(
            {
                "start": round(clock_to_seconds(start_raw), 3),
                "end": round(clock_to_seconds(end_raw.split()[0]), 3),
                "text": spoken,
            }
        )
    return cues


def passages(cues, max_chars=480):
    groups = []
    current = []
    used = 0
    for cue in cues:
        if current and used + len(cue["text"]) > max_chars and current[-1]["text"].endswith((".", "?", "!")):
            groups.append(current)
            current = []
            used = 0
        current.append(cue)
        used += len(cue["text"]) + 1
    if current:
        groups.append(current)
    built = []
    for index, group in enumerate(groups, start=1):
        built.append(
            {
                "id": f"p{index:04d}",
                "start": group[0]["start"],
                "end": group[-1]["end"],
                "text": " ".join(cue["text"] for cue in group),
            }
        )
    return built


def slide_text(path):
    archive = zipfile.ZipFile(path)
    names = [
        name
        for name in archive.namelist()
        if name.startswith("ppt/slides/slide") and name.endswith(".xml")
    ]
    names.sort(key=lambda name: int(name.split("slide")[-1].split(".")[0]))
    pages = []
    for number, name in enumerate(names, start=1):
        root = ET.fromstring(archive.read(name))
        lines = []
        for paragraph in root.iter(A_P):
            line = ""
            for node in paragraph.iter(A_T):
                piece = node.text or ""
                if not piece:
                    continue
                if line and not line[-1].isspace() and not piece[0].isspace():
                    line += " "
                line += piece
            line = re.sub(r"\s+", " ", line).strip()
            if line and line != str(number):
                lines.append(line)
        pages.append({"number": number, "text": "\n".join(lines)})
    return pages


def one_lecture(number):
    stem = f"lec{number:02d}"
    cues = parse_srt(ROOT / "captions" / f"{stem}.srt")
    slides = slide_text(ROOT / "slides" / f"{stem}.pptx")
    return {
        "id": stem,
        "number": number,
        "video": f"videos/{stem}.mp4",
        "caption": f"captions/{stem}.srt",
        "slides_file": f"slides/{stem}.pptx",
        "duration": cues[-1]["end"] if cues else 0,
        "cue_count": len(cues),
        "passage_count": 0,
        "slide_count": len(slides),
        "slides_with_text": sum(1 for slide in slides if slide["text"]),
        "cues": cues,
        "passages": passages(cues),
        "slides": slides,
    }


def main():
    OUT.mkdir(exist_ok=True)
    summary = []
    for number in NUMBERS:
        lecture = one_lecture(number)
        lecture["passage_count"] = len(lecture["passages"])
        (OUT / f"{lecture['id']}.json").write_text(json.dumps(lecture, indent=2))
        summary.append(
            {
                "id": lecture["id"],
                "duration_min": round(lecture["duration"] / 60, 1),
                "cues": lecture["cue_count"],
                "passages": lecture["passage_count"],
                "slides": lecture["slide_count"],
                "slides_with_text": lecture["slides_with_text"],
            }
        )
        print(
            f"{lecture['id']}  {summary[-1]['duration_min']:5.1f} min  "
            f"{lecture['cue_count']:4d} cues  {lecture['passage_count']:4d} passages  "
            f"{lecture['slide_count']:3d} slides"
        )
    manifest = {
        "course": "18.404 / 6.840 Theory of Computation, Fall 2020",
        "lectures": summary,
        "totals": {
            "lectures": len(summary),
            "cues": sum(row["cues"] for row in summary),
            "passages": sum(row["passages"] for row in summary),
            "slides": sum(row["slides"] for row in summary),
        },
    }
    (OUT / "manifest.json").write_text(json.dumps(manifest, indent=2))
    print(json.dumps(manifest["totals"]))


if __name__ == "__main__":
    main()
