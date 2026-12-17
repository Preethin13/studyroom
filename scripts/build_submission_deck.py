"""Complete project deck: the assistant, its architecture, and both pipelines.

Run from the project root:
    .venv/bin/python scripts/build_submission_deck.py
Writes Course_Assistant_Project.pptx.
"""

from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Emu, Inches, Pt

W, H = Inches(13.333), Inches(7.5)
BG = RGBColor(0xF4, 0xF1, 0xEA)
INK = RGBColor(0x1C, 0x19, 0x14)
MUTED = RGBColor(0x5C, 0x56, 0x4C)
RUST = RGBColor(0x8F, 0x2D, 0x21)
SAND = RGBColor(0xC4, 0xB8, 0xA4)
CARD = RGBColor(0xFF, 0xFD, 0xF8)
LINE = RGBColor(0xE4, 0xDD, 0xD2)
DARK = RGBColor(0x2A, 0x24, 0x1E)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
BAND = RGBColor(0xFB, 0xEF, 0xEA)

OUT = "Course_Assistant_Project.pptx"
HEAD, BODY = "Georgia", "Calibri"
TOTAL = 14
WARNINGS = []

try:
    from PIL import ImageFont

    _FONTS = {
        "Georgia": "/System/Library/Fonts/Supplemental/Georgia.ttf",
        "Calibri": "/System/Library/Fonts/Supplemental/Arial.ttf",
    }
except ImportError:  # pragma: no cover
    ImageFont = None


def _lines_needed(text, size, width_in, font):
    if ImageFont is None or not Path(_FONTS[font]).exists():
        return None
    face = ImageFont.truetype(_FONTS[font], int(size * 10))
    limit = width_in * 72 * 10
    total = 0
    for para in text.split("\n"):
        line, count = "", 1
        for word in para.split(" "):
            trial = f"{line} {word}".strip()
            if face.getlength(trial) <= limit:
                line = trial
            else:
                count += 1
                line = word
        total += count
    return total


def add_text(slide, text, x, y, w, h, size=18, bold=False, color=INK, align=PP_ALIGN.LEFT,
             font=BODY, anchor=MSO_ANCHOR.TOP, line=1.0):
    need = _lines_needed(text, size, w, font)
    if need is not None and need * size * 1.2 * line / 72 > h + 0.02:
        WARNINGS.append(f"overflow? {text[:48]!r} needs {need} lines in {h}in")
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    frame = box.text_frame
    frame.word_wrap = True
    frame.margin_left = frame.margin_right = frame.margin_top = frame.margin_bottom = Emu(0)
    frame.vertical_anchor = anchor
    for i, part in enumerate(text.split("\n")):
        p = frame.paragraphs[0] if i == 0 else frame.add_paragraph()
        p.alignment = align
        p.line_spacing = line
        run = p.add_run()
        run.text = part
        run.font.size = Pt(size)
        run.font.bold = bold
        run.font.color.rgb = color
        run.font.name = font
    return box


def shape(slide, kind, x, y, w, h, fill, outline=None):
    item = slide.shapes.add_shape(kind, Inches(x), Inches(y), Inches(w), Inches(h))
    item.fill.solid()
    item.fill.fore_color.rgb = fill
    if outline:
        item.line.color.rgb = outline
    else:
        item.line.fill.background()
    item.shadow.inherit = False
    return item


def card(slide, x, y, w, h, fill=CARD):
    item = shape(slide, MSO_SHAPE.ROUNDED_RECTANGLE, x, y, w, h, fill, LINE)
    item.adjustments[0] = 0.08
    return item


def new_slide(prs, dark=False):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    slide.background.fill.solid()
    slide.background.fill.fore_color.rgb = DARK if dark else BG
    return slide


def header(slide, number, label, title):
    add_text(slide, f"{number}   {label}", 0.7, 0.32, 11, 0.26, 13, True, RUST)
    add_text(slide, title, 0.7, 0.6, 11.9, 0.85, 26, False, INK, font=HEAD, line=0.95)


def footer(slide, page):
    add_text(slide, "Course assistant  ·  Preethi Nanjunda Swamy", 0.7, 7.08, 8, 0.25, 12, False, MUTED)
    add_text(slide, f"{page}  /  {TOTAL}", 11.2, 7.08, 1.4, 0.25, 12, False, MUTED, PP_ALIGN.RIGHT)


def notes(slide, text):
    slide.notes_slide.notes_text_frame.text = text


def node(slide, x, y, w, h, title, body="", fill=CARD):
    card(slide, x, y, w, h, fill)
    add_text(slide, title, x + 0.08, y + 0.1, w - 0.16, 0.34, 13, True, RUST, PP_ALIGN.CENTER)
    if body:
        add_text(slide, body, x + 0.08, y + 0.44, w - 0.16, h - 0.54, 12, False, INK, PP_ALIGN.CENTER)


def harrow(slide, x, y, w=0.28, h=0.16):
    shape(slide, MSO_SHAPE.RIGHT_ARROW, x, y, w, h, RUST)


def varrow(slide, x, y, w=0.16, h=0.32):
    shape(slide, MSO_SHAPE.DOWN_ARROW, x, y, w, h, RUST)


def diamond(slide, x, y, w, h, label):
    item = shape(slide, MSO_SHAPE.DIAMOND, x, y, w, h, BAND, RUST)
    item.line.width = Pt(1.5)
    add_text(slide, label, x + 0.28, y + h / 2 - 0.18, w - 0.56, 0.36, 12, True, RUST, PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)


def row_boxes(slide, labels, y, h, n=None, x0=0.48, right=0.42, arrow_w=0.36):
    """Left-to-right process boxes. labels shorter than n leave empty slots, so rows can align."""
    n = n or len(labels)
    box_w = (13.333 - x0 - right - (n - 1) * arrow_w) / n
    xs = [x0 + i * (box_w + arrow_w) for i in range(n)]
    for i, (title, body) in enumerate(labels):
        node(slide, xs[i], y, box_w, h, title, body)
        if i < len(labels) - 1:
            harrow(slide, xs[i] + box_w + 0.04, y + h / 2 - 0.08, arrow_w - 0.08, 0.16)
    return xs, box_w


def build():
    prs = Presentation()
    prs.slide_width, prs.slide_height = W, H
    prs.core_properties.author = "Preethi Nanjunda Swamy"
    prs.core_properties.title = "A course assistant built from the course files"
    prs.core_properties.subject = "Independent study, 2 December 2026"

    # 1 — Title
    s = new_slide(prs, dark=True)
    shape(s, MSO_SHAPE.RECTANGLE, 0, 0, 0.18, 7.5, RUST)
    add_text(s, "INDEPENDENT STUDY", 0.95, 1.2, 11, 0.3, 14, True, SAND)
    add_text(s, "A course assistant\nbuilt from the lectures", 0.95, 1.65, 11.5, 1.85, 44, False, WHITE, font=HEAD, line=0.95)
    add_text(
        s,
        "What it is, how the pieces fit, and the path of one question.\nRetrieval on this computer. Generation only from the passages that were found.",
        0.95, 3.8, 11.2, 0.8, 18, False, SAND, line=1.05,
    )
    add_text(s, "6.0001     Introduction to Computer Science and Programming in Python", 0.95, 5.0, 11, 0.3, 16, False, WHITE)
    add_text(s, "18.404     Theory of Computation", 0.95, 5.38, 11, 0.3, 16, False, WHITE)
    add_text(s, "Preethi Nanjunda Swamy", 0.95, 6.3, 8, 0.3, 16, True, WHITE)
    add_text(s, "2 December 2026", 0.95, 6.64, 8, 0.28, 14, False, SAND)
    notes(s, "This is the whole project: a study assistant for two MIT courses, built as retrieval-augmented generation. "
             "The next slides are the student view, the courses, the architecture, the build pipeline, and the query pipeline.")

    # 2 — The project
    s = new_slide(prs)
    header(s, "01", "THE PROJECT", "An assistant that answers from the course, and names the lecture")
    add_text(
        s,
        "A student looking through hours of lectures needs the passage that supports an answer. This project is that assistant, for two MIT OpenCourseWare courses. The student chooses one course. Every answer, plan, and practice set stays inside it.",
        0.7, 1.6, 11.9, 1.15, 18, False, INK, line=1.05,
    )
    points = [
        ("The source is the course", "Lecture captions and slide text are the corpus. 6.0001 also includes its problem sets. The assistant does not answer from a general knowledge of the subject."),
        ("The course is chosen first", "The sidebar shows the course code and the full title. That choice selects the index, the calendar, the practice, and the progress record."),
        ("An answer can be refused", "If the retrieved passages do not support the question, nothing is invented. A request for a finished solution is refused before any search."),
    ]
    y = 2.9
    for title, body in points:
        card(s, 0.5, y, 12.3, 1.2)
        add_text(s, title, 0.75, y + 0.15, 3.3, 0.9, 16, True, RUST, anchor=MSO_ANCHOR.MIDDLE)
        add_text(s, body, 4.2, y + 0.15, 8.3, 0.9, 15, False, INK, anchor=MSO_ANCHOR.MIDDLE)
        y += 1.32
    footer(s, 2)
    notes(s, "Open with the need: finding a passage in a long course. Then the three commitments: the course files are the source, one course is open at a time, and the assistant can refuse.")

    # 3 — What the student does
    s = new_slide(prs)
    header(s, "02", "WHAT THE STUDENT DOES", "Five tools. Four are shared. The lab belongs to 6.0001")
    tools = [
        ("Ask", "The student types a question. The answer is written from the passages that were found, and the lecture is named. If those passages do not support an answer, the page says so."),
        ("Plan", "The calendar lists each session and the work that belongs with it. For 6.0001 the dates are on the calendar. For 18.404 each homework is tied to a lecture. That calendar does not give a clock time."),
        ("Practice", "The page opens the lecture the student is on. 6.0001 then uses the in-class questions. 18.404 uses 16 items from the final-exam sample, and the six problem-set lists."),
        ("Progress", "Lectures marked reviewed, and practice questions missed, are stored on this computer. The next session starts from that record. Each course keeps its own place."),
        ("Lab", "On 6.0001 the student can type a short Python program and run it. Theory of Computation does not include that page."),
    ]
    y = 1.58
    for title, body in tools:
        card(s, 0.5, y, 12.3, 1.0)
        add_text(s, title, 0.75, y, 1.7, 1.0, 16, True, RUST, anchor=MSO_ANCHOR.MIDDLE)
        add_text(s, body, 2.6, y + 0.12, 9.9, 0.76, 14, False, INK, anchor=MSO_ANCHOR.MIDDLE)
        y += 1.06
    footer(s, 3)
    notes(s, "Walk the five tools. Practice for 18.404 scores the 16 final-sample items against the solution file. The six problem-set lists point at Sipser, second edition. The full problem text is in the book, not in the PDF.")

    # 4 — Courses
    s = new_slide(prs)
    header(s, "03", "THE TWO COURSES", "Each course is its own corpus, with its own index")
    card(s, 0.5, 1.6, 12.3, 2.5)
    add_text(s, "6.0001", 0.75, 1.75, 2.4, 0.45, 26, False, RUST, font=HEAD)
    add_text(s, "1,452 passages", 9.3, 1.8, 3.2, 0.4, 16, True, RUST, PP_ALIGN.RIGHT)
    add_text(s, "Introduction to Computer Science and Programming in Python", 0.75, 2.25, 11.6, 0.4, 16, False, INK)
    add_text(
        s,
        "The index holds lecture captions, slide text, and problem sets. Practice uses the in-class questions, as a short quiz and a longer practice. The plan follows the course calendar, including when each problem set is due.",
        0.75, 2.75, 11.7, 1.1, 15, False, MUTED, line=1.05,
    )
    card(s, 0.5, 4.25, 12.3, 2.5)
    add_text(s, "18.404", 0.75, 4.4, 2.4, 0.45, 26, False, RUST, font=HEAD)
    add_text(s, "3,171 passages", 9.3, 4.45, 3.2, 0.4, 16, True, RUST, PP_ALIGN.RIGHT)
    add_text(s, "Theory of Computation", 0.75, 4.9, 11.6, 0.4, 16, False, INK)
    add_text(
        s,
        "The index holds lecture captions and slide text. Assignment solutions are not indexed. Practice uses the final-exam sample and six problem-set lists. Those lists point to Sipser, second edition. The plan ties each homework to a lecture.",
        0.75, 5.4, 11.7, 1.1, 15, False, MUTED, line=1.05,
    )
    footer(s, 4)
    notes(s, "Stress that the indexes are separate. A question in Theory of Computation cannot retrieve a Python lecture, and the reverse is also true. The 18.404 homework PDFs are pointers to the textbook, so they are not treated as the problem text.")

    # 5 — A session
    s = new_slide(prs)
    header(s, "04", "A SESSION", "The student opens one course and works only inside it")
    steps = [
        ("1", "Choose", "The sidebar lists 6.0001 and 18.404, each with its code and its full name. Home shows the course that is open."),
        ("2", "Study", "Ask a question, read the plan, or practice the lecture they are on. All three use the open course."),
        ("3", "Keep a record", "Marking a lecture reviewed, and missing a practice question, are saved here. Switching courses does not mix the two records."),
    ]
    y = 1.65
    for n, title, body in steps:
        card(s, 0.5, y, 12.3, 1.35)
        add_text(s, n, 0.75, y, 0.6, 1.35, 26, False, RUST, font=HEAD, anchor=MSO_ANCHOR.MIDDLE)
        add_text(s, title, 1.5, y + 0.18, 3.0, 0.4, 20, True, INK)
        add_text(s, body, 1.5, y + 0.62, 10.9, 0.55, 16, False, MUTED)
        y += 1.5
    footer(s, 5)
    notes(s, "A session is choose, study, record. The course id travels with every request, so the server opens that catalog and that index.")

    # 6 — Method
    s = new_slide(prs)
    header(s, "05", "THE METHOD", "Retrieval-augmented generation: find passages, then write from them")
    method = [
        ("1", "Prepare the corpus once", "The course files are cut into short passages and stored in SQLite. Each passage is turned into 384 numbers by a local encoder and stored in a FAISS index. This runs before anyone asks a question. There is one index per course."),
        ("2", "Retrieve by cosine similarity", "The question is encoded with the same model. FAISS returns the four nearest passages. If the best score is below 0.65, generation does not run. The score measures closeness of meaning, and the gate is what allows the assistant to stop."),
        ("3", "Write only from those passages", "Claude Opus receives the question and the four passages. It cites them, or it returns NOT_SUPPORTED. It does not see the rest of the course. If the writer is unavailable, the page quotes the top passage and still names the lecture."),
    ]
    y = 1.6
    for n, title, body in method:
        card(s, 0.5, y, 12.3, 1.65)
        add_text(s, n, 0.75, y + 0.2, 0.55, 0.5, 26, False, RUST, font=HEAD)
        add_text(s, title, 1.5, y + 0.22, 10.9, 0.4, 18, True, INK)
        add_text(s, body, 1.5, y + 0.68, 10.9, 0.8, 15, False, MUTED, line=1.02)
        y += 1.75
    footer(s, 6)
    notes(s, "This is the method, before the diagrams. Name it as retrieval-augmented generation. The encoder is local. The writer is remote and is constrained to the retrieved text. Re-indexing changes what can be retrieved without retraining a generator.")

    # 7 — Architecture, as a two-lane flow that joins at search
    s = new_slide(prs)
    header(s, "06", "ARCHITECTURE", "Build the index, then every question searches it")
    xs, box_w = row_boxes(s, [
        ("Course files", "Captions and slides"),
        ("Chunk", "SQLite, one row each"),
        ("BGE", "384-d, on this computer"),
        ("FAISS", "One index per course"),
    ], 1.72, 1.22, n=5)
    add_text(s, "BUILD", 0.48, 1.48, 1.4, 0.22, 11, True, RUST)
    varrow(s, xs[3] + box_w / 2 - 0.08, 3.08, 0.16, 0.42)
    add_text(s, "search", xs[3] + box_w / 2 + 0.14, 3.14, 0.7, 0.28, 11, True, RUST)
    row_boxes(s, [
        ("Question", "Plus the course id"),
        ("FastAPI", "Opens that index"),
        ("Embed", "Same BGE model"),
        ("Top 4", "Cosine, gate 0.65"),
        ("Claude Opus", "Cited answer"),
    ], 3.62, 1.22, n=5)
    add_text(s, "ASK", 0.48, 3.38, 1.2, 0.22, 11, True, RUST)
    card(s, 0.48, 5.15, 12.38, 1.6, BAND)
    add_text(
        s,
        "The down arrow is the join. The question is embedded and compared with the index that was built above.\n"
        "Plan, practice, and progress sit outside this flow. They are not embedded, and they are not sent to Claude.",
        0.72, 5.35, 11.95, 1.2, 16, False, INK, line=1.08,
    )
    footer(s, 7)
    notes(s, "Walk the top flow left to right: files, passages, BGE, FAISS. Then the down arrow into Top 4. "
             "Then the bottom flow: the question comes in from React through FastAPI, is embedded with the same model, "
             "and the four nearest passages go to Claude Opus. Encoder: BAAI/bge-small-en-v1.5. "
             "Index: FAISS IndexFlatIP, exact search, inner product on unit vectors. Writer: claude-opus-5-5.")

    # 5 — Workflow model
    s = new_slide(prs)
    header(s, "07", "WORKFLOW", "From the student to an answer in the open course")
    row_boxes(s, [
        ("Student", "Opens the assistant"),
        ("Course", "6.0001 or 18.404"),
        ("Question", "Asked in that course"),
        ("Search", "That index only"),
        ("Answer", "The lecture is named"),
    ], 1.7, 1.35)
    add_text(s, "ALSO IN THIS WORKFLOW", 0.48, 3.25, 6, 0.28, 12, True, RUST)
    lanes = [
        ("Plan", "The calendar for the course that is open."),
        ("Practice", "The current lecture, then that course's questions."),
        ("Progress", "Reviewed lectures are saved on this computer."),
    ]
    for i, (title, body) in enumerate(lanes):
        x = 0.48 + i * 4.2
        node(s, x, 3.6, 3.95, 1.35, title, body)
    card(s, 0.48, 5.2, 12.38, 1.5, BAND)
    add_text(
        s,
        "A due date is answered from the calendar, before any search.\n"
        "A request for a finished solution is refused, and it is not sent to the writer.",
        0.72, 5.4, 11.95, 1.15, 16, False, INK, line=1.08,
    )
    footer(s, 8)
    notes(s, "This is the workflow. The student selects a course, asks, the search stays in that index, and the answer names the lecture. "
             "Plan, practice, and progress are the other activities in the same session. They do not go through the vector index. "
             "The build pipeline and the query pipeline on the next slides are the two parts inside the Search and Answer steps.")

    # 9 — Build pipeline, with a fork into the two indexes
    s = new_slide(prs)
    header(s, "08", "BUILD PIPELINE", "From the course files to one index per course")
    bxs, bw = row_boxes(s, [
        ("1  Read", "Captions and slides"),
        ("2  Chunk", "One row per passage"),
        ("3  Embed", "Title plus the text"),
        ("4  Index", "L2-normalise, FAISS"),
    ], 1.7, 1.2, x0=1.15, right=1.15, arrow_w=0.42)
    index_cx = bxs[3] + bw / 2
    left_cx, right_cx = 3.6, 9.7
    varrow(s, index_cx - 0.08, 3.02, 0.16, 0.36)
    shape(s, MSO_SHAPE.RECTANGLE, left_cx, 3.36, index_cx - left_cx, 0.045, RUST)
    varrow(s, left_cx - 0.08, 3.38, 0.16, 0.34)
    varrow(s, right_cx - 0.08, 3.38, 0.16, 0.34)
    node(s, left_cx - 2.25, 3.82, 4.5, 1.25, "6.0001", "1,452 vectors. Captions, slides, problem sets.")
    node(s, right_cx - 2.25, 3.82, 4.5, 1.25, "18.404", "3,171 vectors. Captions and slides only.")
    card(s, 0.48, 5.35, 12.38, 1.4)
    add_text(
        s,
        "Passages are embedded as the title plus the text, truncated at 256 tokens. They do not get the query prefix.\n"
        "SQLite row i is FAISS vector i. The encoder is BAAI/bge-small-en-v1.5.",
        0.72, 5.55, 11.95, 1.05, 16, False, INK, line=1.08,
    )
    footer(s, 9)
    notes(s, "Follow the arrows. Read, chunk, embed, index, then the flow forks. "
             "The two boxes at the bottom are the two indexes. They are never combined. "
             "The captions are the English caption files shipped with each course. "
             "A changed passage invalidates the saved index, and it is rebuilt.")

    # 6 — Query pipeline, decision diamond
    s = new_slide(prs)
    header(s, "09", "QUERY PIPELINE", "Match the question, then branch on the score")
    qy, qh = 1.85, 1.15
    qw, gap = 2.25, 0.38
    qx = [0.55 + i * (qw + gap) for i in range(3)]
    for i, (title, body) in enumerate([
        ("1  Course", "Open that index"),
        ("2  Embed", "Query prefix, then BGE"),
        ("3  Top 4", "Largest inner products"),
    ]):
        node(s, qx[i], qy, qw, qh, title, body)
        harrow(s, qx[i] + qw + 0.04, qy + qh / 2 - 0.08, gap - 0.08, 0.16)
    dx = qx[2] + qw + gap
    diamond(s, dx, qy - 0.18, 1.7, 1.5, "≥ 0.65")
    harrow(s, dx + 1.74, qy + qh / 2 - 0.08, 0.32, 0.16)
    add_text(s, "yes", dx + 1.72, qy + 0.12, 0.4, 0.22, 11, True, RUST, PP_ALIGN.CENTER)
    node(s, dx + 2.1, qy, 2.35, qh, "4  Claude", "Cite, or abstain")
    varrow(s, dx + 0.77, 3.22, 0.16, 0.42)
    add_text(s, "no", dx + 0.98, 3.28, 0.4, 0.24, 11, True, RUST)
    node(s, dx - 0.4, 3.72, 2.5, 1.05, "Stop", "Do not generate")
    claude_cx = dx + 2.1 + 1.175
    varrow(s, claude_cx - 0.08, 3.08, 0.16, 0.56)
    node(s, dx + 2.1, 3.72, 2.35, 1.05, "If no writer", "Quote the top passage")
    card(s, 0.48, 5.25, 12.38, 1.5, BAND)
    add_text(
        s,
        "A due date is read from the calendar and does not enter this flow.\n"
        "A request for a finished solution is refused before retrieval.",
        0.72, 5.45, 11.95, 1.1, 16, False, INK, line=1.08,
    )
    footer(s, 10)
    notes(s, "This is the decision flow. Left to right until the diamond. Yes means the best cosine is at least 0.65, "
             "so Claude Opus receives the question and the four passages. No means generation does not run. "
             "The Else box is the fallback when the writer is off or returns NOT_SUPPORTED: quote the top passage and name the lecture. "
             "The query prefix is: Represent this sentence for searching relevant passages.")

    # 11 — Models
    s = new_slide(prs)
    header(s, "10", "THE MODELS", "One local encoder, one exact index, one constrained writer")
    models = [
        ("Encoder", "BAAI/bge-small-en-v1.5. A BERT encoder with CLS pooling. Each passage becomes 384 numbers, L2-normalised, and is truncated at 256 tokens. The embedded string is the title plus the text. Only the question receives the query prefix."),
        ("Index", "FAISS IndexFlatIP, one per course. Search is exact nearest neighbour. On these unit vectors, inner product is cosine similarity. SQLite row i is FAISS vector i, so a citation can be traced back to a lecture and a slide."),
        ("Writer", "Claude Opus, model claude-opus-5-5. It is given the question and four numbered passages. It must cite the ones it uses, or return NOT_SUPPORTED. The student page does not display the model name."),
    ]
    y = 1.6
    for title, body in models:
        card(s, 0.5, y, 12.3, 1.65)
        add_text(s, title, 0.75, y + 0.18, 2.1, 1.3, 20, False, RUST, font=HEAD, anchor=MSO_ANCHOR.MIDDLE)
        add_text(s, body, 3.05, y + 0.18, 9.4, 1.3, 15, False, INK, anchor=MSO_ANCHOR.MIDDLE, line=1.02)
        y += 1.75
    footer(s, 11)
    notes(s, "If asked for the algorithm: dense passage retrieval with a bi-encoder, ranked by cosine similarity, then constrained generation. "
             "The query prefix is: Represent this sentence for searching relevant passages. "
             "With no API key, or with WRITER set to local, the page quotes the top passage and still cites it. The key stays in the environment.")

    # 12 — Boundary
    s = new_slide(prs)
    header(s, "11", "WHERE THE WORK HAPPENS", "The index never leaves this computer")
    card(s, 0.5, 1.6, 6.0, 5.05)
    add_text(s, "On this computer", 0.75, 1.8, 5.5, 0.4, 20, False, RUST, font=HEAD)
    add_text(
        s,
        "Both course files and both indexes.\n"
        "The encoder and the FAISS search.\n"
        "The catalog in SQLite.\n"
        "The calendar, the practice questions, and the progress record.\n"
        "The decision to abstain when the score is below 0.65.\n"
        "The lecture caption files. Nothing is transcribed when a student asks.",
        0.75, 2.4, 5.5, 3.9, 16, False, INK, line=1.12,
    )
    card(s, 6.75, 1.6, 6.05, 5.05, BAND)
    add_text(s, "Sent, and only then", 7.0, 1.8, 5.5, 0.4, 20, False, RUST, font=HEAD)
    add_text(
        s,
        "After the gate passes, Claude Opus receives the question and the four passages.\n\n"
        "The rest of the course is not attached. The progress record is not attached. Plan and practice are not attached.",
        7.0, 2.4, 5.5, 3.9, 16, False, INK, line=1.12,
    )
    footer(s, 12)
    notes(s, "Be precise about the request. The body sent to the writer is the question plus the numbered passages the retriever already chose.")

    # 13 — Guarantees
    s = new_slide(prs)
    header(s, "12", "WHAT AN ANSWER IS", "The pipeline is built so a student can check the lecture")
    rules = [
        ("Cited", "A written answer names the passages it used. The page shows the lecture."),
        ("Inside one course", "The course id chooses the index. The other course cannot be retrieved."),
        ("Able to abstain", "Below 0.65, or on NOT_SUPPORTED, the assistant does not invent an answer."),
        ("Not a solution", "A request for finished homework is refused before retrieval."),
    ]
    y = 1.65
    for head, body in rules:
        card(s, 0.5, y, 12.3, 1.15)
        add_text(s, head, 0.75, y, 3.2, 1.15, 18, False, RUST, font=HEAD, anchor=MSO_ANCHOR.MIDDLE)
        add_text(s, body, 4.1, y, 8.4, 1.15, 16, False, INK, anchor=MSO_ANCHOR.MIDDLE)
        y += 1.28
    footer(s, 13)
    notes(s, "These are the properties to defend. Citation, course isolation, abstention, and the refusal to write a finished solution. "
             "After the gate, the only text sent to Claude is the question and the four passages.")

    # 8 — Close
    s = new_slide(prs, dark=True)
    shape(s, MSO_SHAPE.RECTANGLE, 0, 0, 0.18, 7.5, RUST)
    add_text(s, "THE PROJECT", 0.95, 1.25, 11, 0.3, 14, True, SAND)
    add_text(s, "Two courses.\nOne index each.\nAnswers from the passages.", 0.95, 1.75, 11.5, 2.3, 36, False, WHITE, font=HEAD, line=0.98)
    closing = [
        "The student asks, plans, practices, and keeps a record inside the open course.",
        "The build pipeline indexes the lectures once, on this computer.",
        "The query pipeline retrieves by cosine, then Claude Opus writes only from what returned.",
    ]
    y = 4.4
    for line in closing:
        add_text(s, line, 0.95, y, 11.3, 0.4, 18, False, SAND)
        y += 0.5
    add_text(s, "Preethi Nanjunda Swamy     ·     2 December 2026", 0.95, 6.5, 11, 0.35, 16, True, WHITE)
    notes(s, "Close by walking the three lines: the student view, the build pipeline, and the query pipeline. "
             "Encoder: BAAI/bge-small-en-v1.5. Index: FAISS IndexFlatIP. Writer: Claude Opus, claude-opus-5-5.")

    prs.save(OUT)
    print(OUT)
    for warning in WARNINGS:
        print("WARN", warning)


if __name__ == "__main__":
    build()
