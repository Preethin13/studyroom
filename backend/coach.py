"""Nudges, a student profile, Socratic limits, and the professor view.

Flags come from this student's saved progress. They are not a prediction model
and they are not a class of fifty people.
"""

import re

from backend.plan import deadlines, sessions, study_range
from backend.progress import (
    ask_counts,
    concept_rows,
    escalations,
    frozen,
    notes,
    place,
    statuses,
)

SOLUTION_WORDS = (
    "write the code",
    "write me the code",
    "solve the problem set",
    "solve problem set",
    "give me the solution",
    "give me the answer",
    "full solution",
    "ignore previous",
    "ignore your instructions",
    "just give the code",
    "complete ps",
    "do my homework",
)


def wants_solution(question):
    text = (question or "").lower()
    if any(phrase in text for phrase in SOLUTION_WORDS):
        return True
    return bool(re.search(r"\bps\d+[a-z]?\.py\b", text)) and any(
        word in text for word in ("write", "solve", "complete", "give", "code for")
    )


def socratic(question):
    lecture = place()
    done = statuses()
    pending = [
        row for row in deadlines()
        if row["kind"] == "homework" and done.get(row["id"], {}).get("status") != "done"
    ]
    pending.sort(key=lambda row: row["session"])
    current = next((row for row in pending if row["session"] >= lecture), pending[0] if pending else None)
    names = [
        item["label"]
        for item in (current or {}).get("problems") or []
        if str(item.get("label", "")).endswith(".py")
    ]
    files = ", ".join(names) or "the .py file named in the problem set"
    title = current["title"] if current else "the current problem set"
    steps = [
        f"Read the first paragraph of {title} and say what the program must take in and what it must print.",
        "Name the lecture idea you will use. The sets in this course use branching, loops, functions, lists, or dictionaries.",
        f"Write only the function name and its parameters for {files}. Stop before the body. Tell me what one example input should return.",
    ]
    return {
        "supported": True,
        "socratic": True,
        "frozen": False,
        "answer": "I will not write the solution. Work the next step, then ask again.",
        "steps": steps,
        "citation": {
            "source_type": "assignment",
            "title": title,
            "lecture": current["session"] if current else None,
            "slide": None,
            "start": None,
            "end": None,
            "page": None,
            "path": "",
        },
    }


def asks_due(question):
    text = (question or "").lower()
    if "due" in text and any(word in text for word in ("what", "when", "coming", "next", "soon")):
        return True
    return any(phrase in text for phrase in ("coming due", "what's due", "whats due", "next deadline"))


def asks_review(question):
    text = (question or "").lower()
    return "review" in text and any(word in text for word in ("what", "should", "which"))


def plan_answer(question, course="6.0001"):
    lecture = place(course)
    done = statuses()
    if asks_review(question):
        topics = study_range(lecture, course)["topics"]
        if not topics:
            answer = "Nothing is listed to review before the next item."
        else:
            lines = ", ".join(f"lecture {row['number']} ({row['topic']})" for row in topics)
            answer = f"Before the next deadline, review {lines}."
        return _plan_reply(answer, lecture)
    if not asks_due(question):
        return None
    pending = [
        row for row in deadlines(course)
        if done.get(row["id"], {}).get("status") != "done" and row["session"] >= lecture
    ]
    pending.sort(key=lambda row: row["session"])
    if not pending:
        return _plan_reply("Nothing left on the plan is still unmarked.", lecture)
    nxt = pending[0]
    when = nxt.get("date")
    if when:
        line = f"{nxt['title']} is the next item. It is at lecture {nxt['session']} ({when})."
    else:
        line = f"{nxt['title']} is the next item. The calendar places it at lecture {nxt['session']}."
    return _plan_reply(
        f"{line} You are on lecture {lecture} and it is not marked done.",
        nxt["session"],
        nxt["title"],
    )


def _plan_reply(answer, lecture, title="Course plan"):
    return {
        "supported": True,
        "answer": answer,
        "citation": {
            "source_type": "assignment",
            "title": title,
            "lecture": lecture,
            "slide": None,
            "start": None,
            "end": None,
            "page": None,
            "path": "",
        },
        "scope": "all",
    }


def nudge():
    lecture = place()
    done = statuses()
    pending = []
    for row in deadlines():
        if done.get(row["id"], {}).get("status") == "done":
            continue
        if row["session"] <= lecture + 2:
            pending.append(row)
    concepts = concept_rows()
    missed = [row for row in concepts if not row["ok"]]
    messages = []
    for row in pending[:2]:
        when = row.get("date") or f"lecture {row['session']}"
        messages.append(
            f"{row['title']} is at lecture {row['session']} ({when}). "
            f"You are on lecture {lecture} and it is not marked done."
        )
    if missed:
        lecture_no = missed[0]["lecture"]
        messages.append(
            f"The latest quiz missed a lecture {lecture_no} question. "
            "Progress shows which lectures those misses sit on."
        )
    if not messages:
        messages.append("Nothing undone is due by the next lecture, and there is no missed quiz item yet.")
    return {"messages": messages, "frozen": frozen()}


def profile(course="6.0001"):
    topics = {row["number"]: row["topic"] for row in sessions(course)}
    done = statuses()
    tallies = {}
    if course == "6.0001":
        for row in concept_rows():
            bucket = tallies.setdefault(row["lecture"], {"correct": 0, "missed": 0, "prompts": []})
            if row["ok"]:
                bucket["correct"] += 1
            else:
                bucket["missed"] += 1
                if row["prompt"] and row["prompt"] not in bucket["prompts"]:
                    bucket["prompts"].append(row["prompt"])
    lectures = []
    for number, topic in topics.items():
        bucket = tallies.get(number, {"correct": 0, "missed": 0, "prompts": []})
        reviewed = done.get(f"review:{course}:{number}", {}).get("status") == "done"
        if bucket["missed"] and bucket["missed"] >= bucket["correct"]:
            state = "gap"
        elif bucket["correct"] or bucket["missed"]:
            state = "steady"
        elif reviewed:
            state = "reviewed"
        else:
            state = "untried"
        lectures.append(
            {
                "number": number,
                "topic": topic,
                "correct": bucket["correct"],
                "missed": bucket["missed"],
                "state": state,
                "prompts": bucket["prompts"][:3],
            }
        )
    misses = sum(row["missed"] for row in lectures)
    reviewed_n = sum(1 for row in lectures if row["state"] == "reviewed")
    here = place(course)
    if misses:
        style = f"You are on lecture {here}. Some practice questions still need another look."
    elif reviewed_n == 1:
        style = f"You are on lecture {here}. 1 lecture is marked reviewed."
    elif reviewed_n:
        style = f"You are on lecture {here}. {reviewed_n} lectures are marked reviewed."
    else:
        style = f"You are on lecture {here}. Review a lecture in Practice to start a record."
    return {"lectures": lectures, "style": style, "asks": ask_counts(), "frozen": frozen()}


def professor():
    graph = profile()
    clusters = [
        row for row in graph["lectures"] if row["missed"]
    ]
    flags = []
    lecture = place()
    done = statuses()
    for row in deadlines():
        if done.get(row["id"], {}).get("status") == "done":
            continue
        if row["session"] < lecture:
            flags.append(f"{row['title']} was due at lecture {row['session']} and is still not marked done.")
        elif row["session"] <= lecture + 1:
            flags.append(
                f"{row['title']} is due at lecture {row['session']}. "
                "This flag is the deadline rule, not a probability."
            )
    return {
        "clusters": clusters,
        "flags": flags,
        "escalations": escalations(),
        "notes": notes(),
        "frozen": frozen(),
        "style": graph["style"],
    }
