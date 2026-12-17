"""Local course assistant API and student/admin page."""

import json
import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from backend.ask import Catalog, general_note
from backend.coach import nudge, plan_answer, professor, profile, wants_solution
from backend.drill import commit_seal, grade_round, new_round, seal
from backend.plan import CALENDAR, SYLLABUS, deadlines, grading, plan_note, rules, sessions, study_range
from backend.progress import (
    add_note,
    attempts,
    log_ask,
    log_escalation,
    place,
    record_concepts,
    save_attempt,
    set_frozen,
    set_place,
    set_status,
    statuses,
)
from backend.quiz import checkin_counts, checkins, final_questions, grade, grade_final
from backend.rag import render, status
from backend.sandbox import review_python, run_python

log = logging.getLogger(__name__)
ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / "frontend" / "dist"



@asynccontextmanager
async def lifespan(_app):
    try:  # load the embedding model now so the first question is not slow
        catalog.embedder.query("warm up")
    except Exception:
        log.warning("Embedding model could not be warmed up", exc_info=True)
    yield


app = FastAPI(title="Course files assistant", lifespan=lifespan)
catalog = Catalog()
_course_catalogs = {"6.0001": catalog}


def catalog_for(course_id):
    """The 6.0001 catalog is always loaded. Another course loads when its index exists."""
    from backend.courses import COURSES

    course_id = course_id or "6.0001"
    if course_id not in COURSES:
        course_id = "6.0001"
    if course_id in _course_catalogs:
        return _course_catalogs[course_id]
    course = COURSES[course_id]
    if not course.get("db") or not course["db"].exists():
        return None
    loaded = Catalog(db_path=course["db"], index_path=course["index"], meta_path=course["meta"])
    _course_catalogs[course_id] = loaded
    return loaded


class Question(BaseModel):
    question: str
    scope: str = "all"
    course: str = "6.0001"


@app.get("/api/courses")
def courses():
    from backend.courses import public_list

    return {"courses": public_list()}


@app.get("/api/health")
def health():
    return {"ok": True, "chunks": len(catalog.rows), **status()}


@app.get("/api/sources")
def sources():
    return {"counts": catalog.counts()}


@app.post("/api/ask")
def ask(body: Question):
    course_id = body.course or "6.0001"
    chosen = catalog_for(course_id)
    log_ask(body.scope or "all")
    if chosen is None:
        return {
            "supported": False,
            "answer": "The lectures for this course are still being prepared. Please try again in a little while.",
            "scope": body.scope or "all",
        }
    if course_id == "6.0001" and wants_solution(body.question):
        log_escalation(body.question)
        return seal(body.question)
    if course_id != "6.0001" and wants_solution(body.question):
        return {
            "supported": True,
            "socratic": True,
            "answer": "I will not write the finished work. Ask about one idea from the lecture, and I will open a single line.",
            "scope": body.scope or "all",
        }
    planned = plan_answer(body.question, course_id)
    if planned:
        return planned
    asked_slides = "slide" in (body.question or "").lower() or (body.scope or "all") == "slides"
    reply = chosen.ask(body.question, "slides" if asked_slides else (body.scope or "all"))
    if reply["supported"]:
        return render(body.question, reply)
    if not asked_slides or course_id != "6.0001":
        return reply
    parts = ["The slides do not cover that."]
    related = chosen.related(body.question)
    if related:
        written = render(body.question, related)
        parts.append(written["answer"])
        reply["citation"] = written.get("citation")
        if written.get("model"):
            reply["model"] = written["model"]
            reply["passage"] = written.get("passage")
    note = general_note(body.question)
    if note and not related:
        parts.append("In general: " + note)
    reply["supported"] = True
    reply["answer"] = " ".join(parts)
    return reply


@app.get("/api/eval")
def evaluate():
    return catalog.evaluate()


@app.get("/api/eval/starter")
def evaluate_starter():
    return catalog.evaluate_starter()


_pictures = None


@app.get("/api/eval/pictures")
def evaluate_pictures():
    global _pictures
    from backend.pictures import PictureIndex

    if _pictures is None:
        _pictures = PictureIndex.load()
    if _pictures is None:
        return {"ready": False, "correct": 0, "total": 0, "results": []}
    items = json.loads((ROOT / "evals" / "starter.json").read_text())
    results = []
    for item in items:
        got = _pictures.best(item["question"])
        ok = got["lecture"] == item["lecture"]
        results.append(
            {
                "id": item["id"],
                "question": item["question"],
                "ok": ok,
                "lecture": got["lecture"],
                "slide": got["slide"],
            }
        )
    return {
        "ready": True,
        "correct": sum(1 for row in results if row["ok"]),
        "total": len(results),
        "results": results,
    }


@app.get("/api/eval/sciq")
def evaluate_sciq():
    """Saved SciQ retrieval score. The course index is not involved."""
    from backend.sciq import report

    saved = report()
    if saved is None:
        return {"ready": False}
    return {"ready": True, **saved}


class Place(BaseModel):
    lecture: int
    course: str = "6.0001"


class ItemStatus(BaseModel):
    item_id: str
    status: str


class FinalAnswer(BaseModel):
    id: str
    choice: str


class FinalSubmit(BaseModel):
    answers: list[FinalAnswer]


def _course(course):
    return course if course in {"6.0001", "18.404"} else "6.0001"


@app.get("/api/plan")
def course_plan(course: str = "6.0001"):
    course = _course(course)
    lecture = place(course)
    done = statuses()
    rows = []
    for row in deadlines(course):
        state = done.get(row["id"], {"status": "todo", "updated": None})
        if row["session"] == lecture:
            when = "due"
        elif row["session"] < lecture:
            when = "past"
        else:
            when = "later"
        rows.append({**row, "status": state["status"], "updated": state["updated"], "when": when})
    return {
        "place": lecture,
        "note": plan_note(course),
        "sources": [CALENDAR, SYLLABUS] if course == "6.0001" else ["course/18.404/materials/pages/calendar"],
        "grading": grading(course),
        "rules": rules(course),
        "sessions": sessions(course),
        "deadlines": rows,
        "study": study_range(lecture, course),
        "attempts": attempts(),
    }


@app.post("/api/place")
def update_place(body: Place):
    course = _course(body.course)
    limit = max(row["number"] for row in sessions(course))
    return {"place": set_place(body.lecture, limit, course)}


@app.post("/api/progress")
def update_progress(body: ItemStatus):
    known = {row["id"] for row in deadlines("6.0001")} | {row["id"] for row in deadlines("18.404")}
    if body.item_id not in known:
        return {"ok": False}
    return {"ok": True, "status": set_status(body.item_id, body.status)}


@app.get("/api/drill")
def drill_round(course: str = "6.0001"):
    return new_round(_course(course))


class DrillAnswer(BaseModel):
    id: str
    spoken: str
    lecture: int
    word: str


@app.post("/api/drill")
def drill_grade(body: DrillAnswer):
    graded = grade_round(body.id, body.spoken, body.lecture, body.word)
    if graded.get("total"):
        save_attempt("two-voices", graded["score"], graded["total"])
    return graded


class SealCommit(BaseModel):
    seal_id: str
    word: str


@app.post("/api/tutor/commit")
def tutor_commit(body: SealCommit):
    return commit_seal(body.seal_id, body.word)


@app.get("/api/quiz/lectures")
def quiz_lectures():
    return {"lectures": checkin_counts()}


@app.get("/api/quiz/checkins")
def quiz_checkins(lecture: int):
    return {
        "lecture": lecture,
        "note": "Mock quiz from the in-class questions for this lecture. The correct choice is the one marked on that page.",
        "items": checkins(lecture),
    }


@app.post("/api/quiz/checkins")
def quiz_checkins_grade(body: FinalSubmit):
    graded = grade([row.model_dump() for row in body.answers])
    if graded["total"]:
        save_attempt("mock-quiz", graded["score"], graded["total"])
        record_concepts(graded["results"])
    return graded


@app.get("/api/quiz/toc")
def quiz_toc():
    from backend.toc_quiz import packet

    return packet()


@app.post("/api/quiz/toc")
def quiz_toc_grade(body: FinalSubmit):
    from backend.toc_quiz import grade as grade_toc

    graded = grade_toc([row.model_dump() for row in body.answers])
    if graded["total"]:
        save_attempt("toc-final", graded["score"], graded["total"])
        record_concepts(graded["results"])
    return graded


@app.get("/api/quiz/final")
def quiz_final():
    return {
        "source": "course/6.0001/materials/pages/in-class-questions-and-video-solutions",
        "note": "Mock exam drawn from the in-class questions. Quiz 1 and the final quiz are not in the OpenCourseWare files.",
        "questions": final_questions(),
    }


@app.post("/api/quiz/final")
def quiz_final_grade(body: FinalSubmit):
    graded = grade_final([row.model_dump() for row in body.answers])
    if graded["total"]:
        save_attempt("mock-exam", graded["score"], graded["total"])
        record_concepts(graded["results"])
    return graded


class Snippet(BaseModel):
    code: str


class Review(BaseModel):
    filename: str = "snippet.py"
    text: str


class ProfessorNote(BaseModel):
    lecture: int = 0
    text: str


@app.get("/api/nudge")
def course_nudge():
    return nudge()


@app.get("/api/study")
def study(course: str = "6.0001"):
    from backend.study import study_card

    return study_card(_course(course))


class ReviewMark(BaseModel):
    course: str = "6.0001"


@app.post("/api/study")
def study_mark(body: ReviewMark):
    from backend.study import mark_reviewed

    return mark_reviewed(_course(body.course))


@app.get("/api/profile")
def student_profile(course: str = "6.0001"):
    return profile(_course(course))


@app.post("/api/run")
def run_code(body: Snippet):
    return run_python(body.code)


@app.post("/api/review")
def review_code(body: Review):
    name = (body.filename or "").lower()
    if not name.endswith(".py"):
        return {
            "ok": False,
            "filename": body.filename,
            "notes": [
                "The course files do not include a rubric for diagrams, video, or audio, so those are not scored."
            ],
        }
    return review_python(body.filename, body.text)


@app.get("/api/professor")
def professor_view():
    return professor()


@app.post("/api/professor/note")
def professor_note(body: ProfessorNote):
    add_note(body.lecture, body.text)
    return {"ok": True}


@app.post("/api/professor/unfreeze")
def professor_unfreeze():
    set_frozen(False)
    return {"frozen": False}


if DIST.exists():
    app.mount("/assets", StaticFiles(directory=DIST / "assets"), name="assets")


@app.get("/")
def home():
    page = DIST / "index.html"
    if page.exists():
        return FileResponse(page)
    return {"detail": "Frontend build is missing. Run npm run build in frontend/."}
