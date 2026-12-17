"""Three retrieval systems over one lecture.

B1 searches the transcript. B2 adds the words printed on the slides.
M adds the slide images and merges the lists.
"""

import json
import re
from pathlib import Path

from qa.bm25 import BM25, tokenize
from qa.corpus import clock, load_corpus

QUESTIONS = json.loads((Path(__file__).resolve().parent / "questions.json").read_text())
SYSTEMS = ("B1", "B2", "M")


def _unique_slides(pairs):
    seen = []
    found = set()
    for slide, score in pairs:
        if slide in found:
            continue
        found.add(slide)
        seen.append((slide, score))
    return seen


def _rrf(lists, weights, k=60):
    scores = {}
    for order, weight in zip(lists, weights):
        for rank, slide in enumerate(order, start=1):
            scores[slide] = scores.get(slide, 0.0) + weight / (k + rank)
    order = sorted(scores, key=lambda slide: (-scores[slide], slide))
    return order, scores


def _excerpt(text, query, window=6):
    if "\n" in text:
        lines = [line.strip() for line in text.splitlines() if line.strip()]
    else:
        lines = [part.strip() for part in re.split(r"(?<=[.?!])\s+", text.strip()) if part.strip()]
    if not lines:
        return ""
    q = set(tokenize(query))

    def overlap(line):
        tokens = tokenize(line)
        return sum(1 for tok in tokens if tok in q)

    scores = [overlap(line) for line in lines]
    chosen = []
    for index in sorted(range(len(lines)), key=lambda i: (-scores[i], i)):
        if scores[index] == 0 and chosen:
            break
        if index not in chosen:
            chosen.append(index)
        if scores[index] > 0:
            for follow in range(index + 1, min(len(lines), index + 4)):
                if follow not in chosen:
                    chosen.append(follow)
        if len(chosen) >= window:
            break
    if not chosen:
        chosen = list(range(min(window, len(lines))))
    snippet = " ".join(lines[i] for i in sorted(set(chosen)))
    if len(snippet) > 700:
        snippet = snippet[:697].rsplit(" ", 1)[0] + "…"
    return snippet


def _answer_text(system, question, chunk, slide_number, chunks):
    pieces = []
    if chunk is not None:
        pieces.append(_excerpt(chunk["text"], question, window=3 if chunk["kind"] == "transcript" else 6))
    if system != "B1":
        for page in chunks:
            if page["slide"] != slide_number or page["kind"] != "slide_text":
                continue
            extra = _excerpt(page["text"], question, window=6)
            if extra and extra not in pieces:
                pieces.append(extra)
    pieces = [piece for piece in pieces if piece]
    if len(pieces) > 1 and len(" ".join(pieces)) > 900:
        tail = pieces[-1]
        room = max(80, 880 - len(tail))
        head = pieces[0][:room].rsplit(" ", 1)[0]
        pieces = [head, tail]
    return " ".join(pieces)


class Lecture:
    def __init__(self):
        corpus = load_corpus()
        self.title = corpus["title"]
        self.course = corpus["course"]
        self.source = corpus["source"]
        self.slides = {slide["number"]: slide for slide in corpus["slides"]}
        self.chunks = corpus["chunks"]
        self.b1_chunks = [chunk for chunk in self.chunks if chunk["kind"] == "transcript"]
        self.b2_chunks = list(self.chunks)
        self.b1 = BM25([tokenize(chunk["text"]) for chunk in self.b1_chunks])
        self.b2 = BM25([tokenize(chunk["text"]) for chunk in self.b2_chunks])
        self.images = None
        self.image_error = None
        self.cutoff = {
            "B1": self._cutoff(self.b1),
            "B2": self._cutoff(self.b2),
        }

    def load_images(self):
        if self.images is not None or self.image_error:
            return
        try:
            from qa.images import ImageIndex

            self.images = ImageIndex.load(list(self.slides.values()))
        except Exception as exc:
            self.image_error = str(exc)

    def _cutoff(self, index):
        scores = []
        for probe in QUESTIONS["calibration"]:
            ranked = index.rank(probe, limit=1)
            scores.append(ranked[0][1] if ranked else 0.0)
        return max(scores) if scores else 0.0

    def _text_hits(self, system, question):
        index = self.b1 if system == "B1" else self.b2
        chunks = self.b1_chunks if system == "B1" else self.b2_chunks
        ranked = index.rank(question, limit=40)
        pairs = []
        support = {}
        for idx, score in ranked:
            chunk = chunks[idx]
            pairs.append((chunk["slide"], score))
            slot = support.setdefault(chunk["slide"], {"score": -1, "chunk": None, "kinds": set()})
            slot["kinds"].add(chunk["kind"])
            if score > slot["score"]:
                slot["score"] = score
                slot["chunk"] = chunk
        slides = _unique_slides(pairs)
        return slides, support

    def ask(self, question, system):
        question = (question or "").strip()
        if system not in SYSTEMS:
            raise ValueError(system)
        if not question:
            return self._empty(system)
        slides, support = self._text_hits("B1" if system == "B1" else "B2", question)
        text_order = [number for number, _score in slides]
        image_top = set()
        if system == "M" and self.images is not None:
            ranked_images = self.images.rank(question)
            image_order = [number for number, _score in ranked_images]
            image_top = set(image_order[:5])
            # Text is weighted higher so a clear wording match is not replaced by a lookalike slide.
            fused, fused_scores = _rrf([text_order, image_order[:5]], (2.0, 1.0))
            order = [(number, fused_scores[number]) for number in fused]
        else:
            order = slides
        top = order[0][0] if order else None
        best_text = slides[0][1] if slides else 0.0
        text_ok = best_text > self.cutoff["B1" if system == "B1" else "B2"]
        # A picture can change which slide is cited. It does not answer a question the words do not support.
        refused = not text_ok
        hits = []
        for number, score in order[:5]:
            slide = self.slides[number]
            kinds = sorted(support.get(number, {}).get("kinds", []))
            if number in image_top:
                kinds = kinds + ["image"]
            hits.append(
                {
                    "slide": number,
                    "title": slide["title"],
                    "time": clock(slide["start"]),
                    "image": f"/media/{slide['image']}",
                    "score": round(float(score), 4),
                    "via": kinds,
                }
            )
        citation = None
        answer = "This lecture does not support an answer to that. I will not guess."
        if not refused and top is not None:
            chunk = support.get(top, {}).get("chunk")
            if chunk is None and system == "M":
                chunk = next((item for item in self.b2_chunks if item["slide"] == top and item["kind"] == "slide_text"), None)
            slide = self.slides[top]
            answer = _answer_text(system, question, chunk, top, self.b2_chunks) or slide["title"]
            citation = {
                "slide": top,
                "title": slide["title"],
                "time": clock(chunk["start"] if chunk else slide["start"]),
                "image": f"/media/{slide['image']}",
                "kind": chunk["kind"] if chunk else "image",
            }
        return {
            "system": system,
            "question": question,
            "refused": refused,
            "answer": answer,
            "citation": citation,
            "ranked": [hit["slide"] for hit in hits],
            "hits": [] if refused else hits,
            "image_index": self.images.name if self.images is not None else None,
            "image_error": self.image_error,
        }

    def _empty(self, system):
        return {
            "system": system,
            "question": "",
            "refused": True,
            "answer": "Ask a question from the lecture.",
            "citation": None,
            "ranked": [],
            "hits": [],
            "image_index": self.images.name if self.images is not None else None,
            "image_error": self.image_error,
        }

    def ask_all(self, question):
        return [self.ask(question, system) for system in SYSTEMS]
