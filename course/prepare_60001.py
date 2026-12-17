"""Turn the 6.0001 Fall 2016 OCW zip into lecture records, problem sets, and quizzes."""

import json
import re
import zipfile
from html import unescape
from pathlib import Path

from pypdf import PdfReader

ROOT = Path(__file__).resolve().parents[1]
MATERIALS = ROOT / "course" / "6.0001" / "materials"
STATIC = MATERIALS / "static_resources"
PROCESSED = ROOT / "course" / "6.0001" / "processed"
ASSIGNMENTS = ROOT / "course" / "6.0001" / "assignments"
QUIZ_PATH = ROOT / "evals" / "inclass.json"
PLAN_PATH = ROOT / "course" / "6.0001" / "plan.json"

VIDEOS = {
    1: ("nykOeWgQcHM", "What is computation?"),
    2: ("0jljZRnHwOI", "Branching and iteration"),
    3: ("SE4P7IVCunE", "String manipulation, guess and check, approximations, bisection"),
    4: ("MjbuarJ7SE0", "Decomposition, abstractions, functions"),
    5: ("RvRKT-jXvko", "Tuples, lists, aliasing, mutability, cloning"),
    6: ("WPSeyjX1-4s", "Recursion, dictionaries"),
    7: ("9H6muyZjms0", "Testing, debugging, exceptions, assertions"),
    8: ("-DP1i2ZU9gk", "Object oriented programming"),
    9: ("FlGjISF3l78", "Python classes and inheritance"),
    10: ("o9nW0uBqvEo", "Understanding program efficiency, part 1"),
    11: ("7lQXYl_L28w", "Understanding program efficiency, part 2"),
    12: ("6LOwPhPDwVc", "Searching and sorting"),
}

# Lecture where the syllabus calendar says the item is due or given.
DUE_AT = {
    "ps0": 3,
    "ps1": 5,
    "ps2": 7,
    "quiz1": 7,
    "ps3": 9,
    "ps4": 10,
    "ps5": 12,
    "final": 12,
}

SET_ZIPS = {
    "ps0": "*ps0.zip",
    "ps1": None,
    "ps2": "*ps2.zip",
    "ps3": "*PS3.zip",
    "ps4": "*ps4.zip",
    "ps5": "*ps5.zip",
}


def stamp(value):
    hours, minutes, rest = value.strip().split(":")
    seconds, millis = rest.split(",")
    return int(hours) * 3600 + int(minutes) * 60 + int(seconds) + int(millis) / 1000.0


def cues_from_srt(path):
    raw = path.read_text(errors="ignore").replace("\r", "")
    cues = []
    for block in raw.split("\n\n"):
        lines = [line.strip() for line in block.splitlines() if line.strip()]
        if len(lines) < 2 or "-->" not in lines[1] and "-->" not in lines[0]:
            timing = next((line for line in lines if "-->" in line), "")
            if not timing:
                continue
        timing = next(line for line in lines if "-->" in line)
        text = " ".join(line for line in lines if "-->" not in line and not line.isdigit())
        text = re.sub(r"<[^>]+>", "", text)
        text = " ".join(text.split())
        if not text:
            continue
        start, end = [stamp(part) for part in timing.split("-->")]
        cues.append({"start": round(start, 3), "end": round(end, 3), "text": text})
    return cues


def passages_from(cues, max_chars=480):
    groups = []
    buf = []
    start = end = None
    for cue in cues:
        if not buf:
            start = cue["start"]
        trial = " ".join(buf + [cue["text"]])
        if buf and len(trial) > max_chars and buf[-1][-1:] in ".?!":
            groups.append({"id": len(groups) + 1, "start": start, "end": end, "text": " ".join(buf)})
            buf = [cue["text"]]
            start = cue["start"]
        else:
            buf.append(cue["text"])
        end = cue["end"]
    if buf:
        groups.append({"id": len(groups) + 1, "start": start, "end": end, "text": " ".join(buf)})
    return groups


def slides_from_pdf(path):
    reader = PdfReader(str(path))
    slides = []
    for number, page in enumerate(reader.pages, start=1):
        text = " ".join((page.extract_text() or "").split())
        if len(text) >= 8:
            slides.append({"number": number, "text": text})
    return slides


def best_srt(youtube_id):
    hits = list(STATIC.glob(f"*{youtube_id}.srt"))
    return max(hits, key=lambda path: path.stat().st_size)


def lecture_pdf(number):
    hits = list(STATIC.glob(f"*Lec{number}.pdf"))
    return hits[0] if hits else None


def lecture_code(number):
    hits = sorted(STATIC.glob(f"*lec{number}_*.py"))
    chunks = []
    for path in hits:
        text = path.read_text(errors="ignore")
        if text.strip():
            chunks.append({"file": path.name.split("_", 1)[-1], "text": text[:4000]})
    return chunks


def plain(html):
    html = re.sub(r"<br\s*/?>", " ", html, flags=re.I)
    html = re.sub(r"<[^>]+>", " ", html)
    return " ".join(unescape(html).split())


def inclass_questions():
    folder = MATERIALS / "pages" / "in-class-questions-and-video-solutions"
    items = []
    for path in sorted(folder.glob("lecture-*/index.html")):
        if "video-solutions" in path.parent.name:
            continue
        lecture = int(path.parent.name.split("-")[1])
        html = path.read_text(errors="ignore")
        parts = re.split(r'<div class="multiple-choice-question"', html)
        for index, part in enumerate(parts[1:], start=1):
            prompt_html = parts[index - 1].split("</fieldset>")[-1]
            prompt_html = re.sub(r"<script[\s\S]*?</script>", " ", prompt_html)
            prompt = plain(prompt_html)
            for marker in ("Download transcript", "English"):
                if marker in prompt:
                    prompt = prompt.split(marker)[-1].strip()
            prompt = prompt[-280:].strip()
            prompt = re.sub(r"^.*Video Solutions Lecture \d+\s+", "", prompt).strip()
            choices = []
            answer = None
            for option, kind in re.findall(
                r'class="multiple-choice-div"(.*?)correctness-icon-(correct|wrong)',
                part,
                re.S,
            ):
                label = plain(option.split("<span")[0]).lstrip(">").strip()
                if not label or label.lower() in {"close", "check"}:
                    continue
                choices.append(label)
                if kind == "correct":
                    answer = label
            if not answer or len(choices) < 2 or len(prompt) < 12:
                continue
            items.append(
                {
                    "id": f"lec{lecture}-q{index}",
                    "lecture": lecture,
                    "prompt": prompt,
                    "choices": choices,
                    "answer": answer,
                }
            )
    return items


def due_line(text):
    match = re.search(r"Due:\s*([^\n]+)", text)
    if not match:
        return None
    return " ".join(match.group(1).split())


def extract_sets():
    ASSIGNMENTS.mkdir(parents=True, exist_ok=True)
    saved = {}
    ps1 = next(STATIC.glob("*ps1.pdf"))
    target = ASSIGNMENTS / "ps1.pdf"
    target.write_bytes(ps1.read_bytes())
    saved["ps1"] = [target]
    for key, pattern in SET_ZIPS.items():
        if pattern is None:
            continue
        archive = next(STATIC.glob(pattern))
        written = []
        with zipfile.ZipFile(archive) as bundle:
            for name in bundle.namelist():
                if not name.lower().endswith(".pdf") or name.startswith("__MACOSX"):
                    continue
                dest = ASSIGNMENTS / f"{key}-{Path(name).name}"
                dest.write_bytes(bundle.read(name))
                written.append(dest)
        saved[key] = written
    return saved


def problem_rows(paths):
    rows = []
    for path in paths:
        reader = PdfReader(str(path))
        text = "\n".join((page.extract_text() or "") for page in reader.pages)
        files = re.findall(r"\b(ps\d+[a-z]?\.py)\b", text, re.I)
        seen = []
        for filename in files:
            if filename.lower() not in seen:
                seen.append(filename.lower())
        if seen:
            for index, filename in enumerate(seen, start=1):
                rows.append({"number": str(index), "book": "", "label": filename, "optional": False})
        else:
            rows.append({"number": "1", "book": "", "label": path.name, "optional": False})
        due = due_line(text)
        if due:
            rows.append({"_due": due})
    due = next((row["_due"] for row in rows if "_due" in row), None)
    return [row for row in rows if "_due" not in row], due


def build_plan(sets):
    sessions = [
        {"number": number, "topic": topic, "key_date": None}
        for number, (_video, topic) in VIDEOS.items()
    ]
    key_dates = {
        1: "Problem set 0 released",
        2: "Problem set 1 released",
        3: "Problem set 0 due",
        4: "Problem set 2 released",
        5: "Problem set 1 due",
        6: "Problem set 3 released",
        7: "Problem set 2 due; Quiz 1",
        9: "Problem set 3 due; Problem set 4 released",
        10: "Problem set 4 due; Problem set 5 released",
        12: "Problem set 5 due; Final quiz",
    }
    for session in sessions:
        session["key_date"] = key_dates.get(session["number"])
    deadlines = []
    for key, session in DUE_AT.items():
        if key == "quiz1":
            deadlines.append(
                {
                    "id": "quiz1",
                    "title": "Quiz 1",
                    "session": session,
                    "kind": "exam",
                    "file": "",
                    "date": None,
                    "problems": [],
                    "note": "The syllabus places Quiz 1 at lecture 7. The quiz itself is not in the OpenCourseWare files.",
                }
            )
            continue
        if key == "final":
            deadlines.append(
                {
                    "id": "final",
                    "title": "Final quiz",
                    "session": session,
                    "kind": "exam",
                    "file": "",
                    "date": None,
                    "problems": [],
                    "note": "The syllabus places the final quiz at lecture 12. The quiz itself is not in the OpenCourseWare files.",
                }
            )
            continue
        problems, due = problem_rows(sets[key])
        deadlines.append(
            {
                "id": key,
                "title": f"Problem set {key[-1]}",
                "session": session,
                "kind": "homework",
                "file": sets[key][0].name,
                "date": due,
                "problems": problems,
            }
        )
    return {
        "course": "6.0001",
        "grading": [
            {"activity": "Problem sets", "weight": "30%", "detail": "6 problem sets, graded out of 10"},
            {"activity": "Finger exercises", "weight": "10%", "detail": "Mandatory. Not included in the OpenCourseWare files"},
            {"activity": "Quiz 1", "weight": "20%", "detail": "Closed book, one page of notes"},
            {"activity": "Final quiz", "weight": "40%", "detail": "Closed book, two pages of notes"},
        ],
        "rules": [
            "Lectures meet twice a week for 1 hour. Recitation is once a week for 1 hour.",
            "The course uses Python 3.5. The textbook is Guttag, Introduction to Computation and Programming Using Python, second edition, 2016.",
            "Students start with two late days. One more can be earned for each day a set is early, up to three late days at once. No other extensions.",
            "Before the final quiz, at most two problem sets can be dropped and their weight moved onto the final.",
            "The syllabus calendar gives the lecture for each deadline. A problem-set file may also print a clock time.",
        ],
        "sessions": sessions,
        "deadlines": deadlines,
    }


def main():
    PROCESSED.mkdir(parents=True, exist_ok=True)
    totals = {"lectures": 0, "cues": 0, "passages": 0, "slides": 0}
    for number, (youtube_id, _topic) in VIDEOS.items():
        cues = cues_from_srt(best_srt(youtube_id))
        pdf = lecture_pdf(number)
        slides = slides_from_pdf(pdf) if pdf else []
        record = {
            "id": f"lec{number:02d}",
            "number": number,
            "video": youtube_id,
            "slides_file": pdf.name if pdf else "",
            "cue_count": len(cues),
            "passage_count": 0,
            "slide_count": len(slides),
            "cues": cues,
            "passages": passages_from(cues),
            "slides": slides,
            "code": lecture_code(number),
        }
        record["passage_count"] = len(record["passages"])
        (PROCESSED / f"lec{number:02d}.json").write_text(json.dumps(record))
        totals["lectures"] += 1
        totals["cues"] += len(cues)
        totals["passages"] += record["passage_count"]
        totals["slides"] += len(slides)
        print(f"lec{number:02d} cues {len(cues)} passages {record['passage_count']} slides {len(slides)} code {len(record['code'])}")
    (PROCESSED / "manifest.json").write_text(json.dumps(totals, indent=2))
    questions = inclass_questions()
    QUIZ_PATH.write_text(json.dumps(questions, indent=2))
    print("in-class questions", len(questions))
    plan = build_plan(extract_sets())
    PLAN_PATH.write_text(json.dumps(plan, indent=2))
    for row in plan["deadlines"]:
        print(row["id"], "lecture", row["session"], row.get("date"), "problems", len(row["problems"]))
    print(totals)


if __name__ == "__main__":
    main()
