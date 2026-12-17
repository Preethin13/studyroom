"""Final independent-study meeting. Speak in about 10 minutes, then demonstrate.

    .venv/bin/python scripts/build_final_meeting_deck.py
Writes Final_Independent_Study_16_December.pptx.
"""

from pathlib import Path

from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE, XL_LABEL_POSITION, XL_LEGEND_POSITION, XL_TICK_MARK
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

OUT = "Final_Independent_Study_16_December.pptx"
HEAD, BODY = "Georgia", "Calibri"
TOTAL = 13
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
    add_text(slide, title, 0.7, 0.62, 11.9, 0.9, 28, False, INK, font=HEAD, line=0.95)


def footer(slide, page):
    add_text(slide, "Independent study  ·  Preethi Nanjunda Swamy", 0.7, 7.08, 8, 0.25, 12, False, MUTED)
    add_text(slide, f"{page}  /  {TOTAL}", 11.2, 7.08, 1.4, 0.25, 12, False, MUTED, PP_ALIGN.RIGHT)


def notes(slide, text):
    slide.notes_slide.notes_text_frame.text = text


def arrow(slide, x, y):
    shape(slide, MSO_SHAPE.RIGHT_ARROW, x, y, 0.28, 0.2, SAND)


def metric_chart(slide, x, y, w, h):
    data = CategoryChartData()
    data.categories = ["Recall at 5", "Recall at 1", "MRR"]
    data.add_series("Lecture wording, 48 questions", (1.0, 0.854, 0.915))
    data.add_series("Student's words, 14 questions", (0.857, 0.500, 0.648))
    frame = slide.shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED, Inches(x), Inches(y), Inches(w), Inches(h), data)
    chart = frame.chart
    chart.has_title = False
    chart.has_legend = True
    chart.legend.include_in_layout = False
    chart.legend.position = XL_LEGEND_POSITION.BOTTOM
    chart.legend.font.size = Pt(13)
    chart.legend.font.name = BODY
    chart.legend.font.color.rgb = INK

    plot = chart.plots[0]
    plot.gap_width = 80
    plot.has_data_labels = True
    labels = plot.data_labels
    labels.font.size = Pt(12)
    labels.font.bold = True
    labels.font.name = BODY
    labels.font.color.rgb = INK
    labels.number_format = "0.00"
    labels.position = XL_LABEL_POSITION.OUTSIDE_END

    for series, color in zip(chart.series, (RUST, DARK)):
        series.format.fill.solid()
        series.format.fill.fore_color.rgb = color
        series.format.line.fill.background()

    values = chart.value_axis
    values.minimum_scale = 0
    values.maximum_scale = 1.2
    values.has_major_gridlines = False
    values.has_minor_gridlines = False
    values.major_tick_mark = XL_TICK_MARK.NONE
    values.minor_tick_mark = XL_TICK_MARK.NONE
    values.format.line.fill.background()
    values.tick_labels.font.size = Pt(12)
    values.tick_labels.font.name = BODY
    values.tick_labels.font.color.rgb = MUTED
    values.tick_labels.number_format = "0.0"

    categories = chart.category_axis
    categories.has_major_gridlines = False
    categories.major_tick_mark = XL_TICK_MARK.NONE
    categories.format.line.color.rgb = SAND
    categories.tick_labels.font.size = Pt(14)
    categories.tick_labels.font.name = BODY
    categories.tick_labels.font.color.rgb = INK
    return chart


def flow_box(slide, x, y, w, h, title, body):
    card(slide, x, y, w, h)
    add_text(slide, title, x + 0.14, y + 0.16, w - 0.28, 0.7, 16, True, INK, align=PP_ALIGN.CENTER)
    add_text(slide, body, x + 0.16, y + 0.9, w - 0.32, h - 1.05, 13, False, MUTED, align=PP_ALIGN.CENTER, line=1.02)


def build():
    prs = Presentation()
    prs.slide_width, prs.slide_height = W, H
    prs.core_properties.author = "Preethi Nanjunda Swamy"
    prs.core_properties.title = "Final independent study meeting"
    prs.core_properties.subject = "16 December 2026"

    # 1
    s = new_slide(prs, dark=True)
    shape(s, MSO_SHAPE.RECTANGLE, 0, 0, 0.18, 7.5, RUST)
    add_text(s, "FINAL MEETING", 0.95, 1.35, 11, 0.3, 14, True, SAND)
    add_text(s, "A course assistant\nbuilt from the lectures", 0.95, 1.85, 11.5, 1.9, 44, False, WHITE, font=HEAD, line=0.95)
    add_text(
        s,
        "Studyroom answers from the lecture files, names the lecture,\nand retrieves the passage when a student asks in their own words.",
        0.95, 4.05, 11.2, 0.85, 18, False, SAND, line=1.05,
    )
    add_text(s, "6.0001   Introduction to Computer Science and Programming in Python", 0.95, 5.15, 11, 0.32, 16, False, WHITE)
    add_text(s, "18.404   Theory of Computation", 0.95, 5.5, 11, 0.32, 16, False, WHITE)
    add_text(s, "Preethi Nanjunda Swamy", 0.95, 6.3, 8, 0.3, 16, True, WHITE)
    add_text(s, "16 December 2026", 0.95, 6.64, 8, 0.28, 14, False, SAND)
    notes(s, "About 20 seconds. I am Preethi. This semester I built Studyroom from the lecture files of two MIT OpenCourseWare courses. "
             "The search and the indexes stay on this computer. The page answers from those files and names the lecture. "
             "About ten minutes on the slides, then two minutes on the page, then questions.")

    # 2
    s = new_slide(prs)
    header(s, "01", "PROBLEM AND OBJECTIVES", "A useful answer has to come from the lecture the student is in.")
    aims = [
        ("The problem", "A semester of captions and slides is too long to reread for one question. Matching the exact words on a slide works only when the student copies those words. The useful case is their own phrasing, still tied to the right moment in class."),
        ("Stay with the course", "The answer may use only the files of the course that is open. It names the lecture, and for a spoken passage it names the time in the caption. When those files do not support the question, the page says so."),
        ("Measure it", "Meaning search embeds the question and the passages, then ranks by cosine similarity. I score it against BM25, a word-search baseline, on the same questions. Slide images sit in a separate CLIP index."),
    ]
    y = 1.7
    for title, body in aims:
        card(s, 0.55, y, 12.2, 1.6)
        add_text(s, title, 0.8, y + 0.18, 3.1, 1.25, 18, True, RUST, anchor=MSO_ANCHOR.MIDDLE)
        add_text(s, body, 4.1, y + 0.22, 8.3, 1.2, 16, False, INK, line=1.02)
        y += 1.72
    footer(s, 2)
    notes(s, "About 55 seconds. The problem is finding the right moment in a long set of lecture files when the student does not copy the slide. "
             "Three objectives. Retrieve that moment from the student's own wording. Answer only from the open course, and name the lecture and the caption time. "
             "Measure meaning search against BM25 on the same questions. Slide pictures are a separate CLIP index, so they can be compared on their own. "
             "The spoken text is the English caption file that came with each OpenCourseWare zip.")

    # 3
    s = new_slide(prs)
    header(s, "02", "THE COURSES", "Two OpenCourseWare archives. Each one is its own catalog and its own index.")
    courses = [
        ("6.0001", "1,452 passages", "Introduction to Computer Science and Programming in Python. Fall 2016. Ana Bell, Eric Grimson, and John Guttag.\n\nTwelve lectures: caption files, slide text, and the problem sets. Practice uses the in-class questions. A short Python lab belongs to this course."),
        ("18.404 / 6.840", "3,171 passages", "Theory of Computation. Fall 2020. Michael Sipser.\n\nLecture captions and slide text. Practice uses 16 questions scored from the final sample, plus six problem-set lists that point into Sipser, second edition."),
    ]
    for i, (title, stat, body) in enumerate(courses):
        x = 0.55 + i * 6.4
        card(s, x, 1.7, 6.15, 4.15)
        add_text(s, title, x + 0.3, 1.9, 5.55, 0.4, 22, False, RUST, font=HEAD)
        add_text(s, stat, x + 0.3, 2.4, 5.55, 0.4, 20, True, INK)
        add_text(s, body, x + 0.3, 3.0, 5.55, 2.55, 16, False, MUTED, line=1.05)
    add_text(s, "The sidebar chooses the course. A question searches only that course’s index.", 0.7, 6.05, 12, 0.4, 16, True, INK)
    footer(s, 3)
    notes(s, "About 55 seconds. 6.0001 is the Fall 2016 Python course: twelve lectures, captions, slides, and problem sets, 1,452 passages. "
             "18.404 is Sipser’s Fall 2020 theory course: captions and slides, 3,171 passages. Practice there is 16 scored questions from the final sample and six problem-set lists into the second edition of the book. "
             "The indexes are separate. Opening one course means the search cannot retrieve the other.")

    # 4
    s = new_slide(prs)
    header(s, "03", "WHAT THE STUDENT DOES", "Four pages, all reading the course that is open.")
    pages = [
        ("Ask", "A question in the student’s own words. The answer is written from the retrieved passages. Under it, the page shows the lecture and, for a caption, the time range."),
        ("Plan", "Deadlines from that course’s calendar. 6.0001 uses the dated lecture plan. 18.404 uses the session calendar, including the midterm and the final."),
        ("Practice", "Review the current lecture, then questions from the archive. 6.0001 uses the in-class questions. 18.404 uses the final sample and the problem-set lists."),
        ("Progress", "Lectures already reviewed, stored on this computer, and kept separate for each course."),
    ]
    for i, (title, body) in enumerate(pages):
        x = 0.45 + i * 3.22
        card(s, x, 1.75, 3.08, 4.7)
        add_text(s, title, x + 0.2, 2.0, 2.68, 0.5, 22, False, RUST, font=HEAD)
        add_text(s, body, x + 0.2, 2.7, 2.68, 3.4, 15, False, MUTED, line=1.05)
    footer(s, 4)
    notes(s, "About 50 seconds. Ask is the retrieval. The answer cites the lecture, and a spoken passage also cites the caption time. "
             "Plan is the calendar of the open course. Practice is review plus questions that exist in the archive: in-class questions for 6.0001, and for 18.404 the final sample plus the problem-set lists. "
             "Progress remembers which lectures have been reviewed, per course, on this computer. I will open Ask and Plan in the demonstration.")

    # 5
    s = new_slide(prs)
    header(s, "04", "THE SYSTEM", "The page, the catalog, and the search all stay on this computer.")
    pieces = [
        ("Student page", "React. The sidebar sets the course. Ask, Plan, Practice, and Progress all read that choice."),
        ("Server", "FastAPI. The question is sent with the course, and the reply comes back with the lecture citation."),
        ("Catalog", "SQLite. One row per passage: the text, the lecture, the slide or page, and the caption start and end."),
        ("Search", "BAAI/bge-small-en-v1.5 embeds the question. FAISS searches only the index of the open course."),
        ("Writer", "Claude sees the question and the numbered passages, and the reply cites them. With no writer, the page quotes the closest passage."),
    ]
    y = 1.62
    for title, body in pieces:
        card(s, 0.55, y, 12.2, 0.98)
        add_text(s, title, 0.8, y + 0.12, 2.5, 0.74, 16, True, RUST, anchor=MSO_ANCHOR.MIDDLE)
        add_text(s, body, 3.5, y + 0.14, 8.9, 0.72, 16, False, INK, anchor=MSO_ANCHOR.MIDDLE)
        y += 1.05
    footer(s, 5)
    notes(s, "About 55 seconds. This is retrieval-augmented generation. React talks to FastAPI on this computer. "
             "SQLite holds every passage. BGE and FAISS do the search locally. Only after retrieval does the question, with those passages, go to Claude. "
             "The student page does not show the model name. If Claude is unavailable, the closest passage is quoted and the lecture is still named.")

    # 6
    s = new_slide(prs)
    header(s, "05", "HOW THE INDEX IS BUILT", "Each passage becomes one vector. Each course keeps its own index.")
    index_cards = [
        ("Title plus text", "The embedded string is the passage title and then the text. The vector can tell a caption, a slide, and a problem set apart."),
        ("Questions are marked", "A question starts with the BGE instruction: represent this sentence for searching relevant passages. Passages do not."),
        ("384 numbers", "BERT, CLS pooling, L2-normalised, at most 256 tokens. On normalised vectors, inner product is cosine similarity."),
        ("Exact search", "FAISS IndexFlatIP. One index for 6.0001, one for 18.404. The index rebuilds when the model or the passage text changes."),
    ]
    for i, (title, body) in enumerate(index_cards):
        col, row = i % 2, i // 2
        x = 0.55 + col * 6.4
        y = 1.7 + row * 2.5
        card(s, x, y, 6.15, 2.35)
        add_text(s, title, x + 0.3, y + 0.22, 5.55, 0.4, 20, True, RUST)
        add_text(s, body, x + 0.3, y + 0.75, 5.55, 1.35, 16, False, INK, line=1.05)
    footer(s, 6)
    notes(s, "About 55 seconds. I embed title and text together, which helps when the student does not repeat the lecture’s words. "
             "Only the question receives the BGE query instruction. The model is BAAI/bge-small-en-v1.5: 384 dimensions, CLS pooling, L2-normalised, so FAISS inner product is cosine. "
             "IndexFlatIP is exact search, not an approximation. There are two indexes, and each rebuilds if the passages change.")

    # 7
    s = new_slide(prs)
    header(s, "06", "HOW A QUESTION IS ANSWERED", "Retrieve first. Write only from what was retrieved.")
    steps = [
        ("1", "Choose the index", "The course in the sidebar selects the FAISS file. 6.0001 and 18.404 are never searched together."),
        ("2", "Take the four nearest", "The question is embedded the same way as the passages. FAISS returns the four closest by cosine similarity."),
        ("3", "Require 0.65", "The closest passage must score at least 0.65. On this catalog, answerable questions scored about 0.67 and up, and outside questions about 0.61 and down."),
        ("4", "Cite the lecture", "Claude may use only those numbered passages and cites them. The page shows the lecture and, for speech, the caption time. Otherwise the closest passage is quoted."),
    ]
    y = 1.62
    for n, title, body in steps:
        card(s, 0.55, y, 12.2, 1.22)
        add_text(s, n, 0.75, y + 0.15, 0.5, 0.92, 22, False, RUST, font=HEAD, anchor=MSO_ANCHOR.MIDDLE)
        add_text(s, title, 1.4, y + 0.12, 3.1, 0.98, 16, True, INK, anchor=MSO_ANCHOR.MIDDLE)
        add_text(s, body, 4.6, y + 0.14, 7.85, 0.96, 15, False, MUTED, anchor=MSO_ANCHOR.MIDDLE)
        y += 1.3
    footer(s, 7)
    notes(s, "About 55 seconds. Four steps. The sidebar picks the index. FAISS returns four passages. "
             "I set the gate at 0.65 because answerable questions on this catalog scored about 0.67 and higher, and questions from outside the course scored about 0.61 and lower. "
             "Claude Opus writes from the numbered passages and cites them. The page shows the lecture and the caption time. If the writer is unavailable, the student still sees the closest passage and its citation.")

    # 8
    s = new_slide(prs)
    header(s, "07", "EVALUATION METRICS", "How often meaning search returns the right passage.")
    add_text(s, "A hit is the expected lecture, with the expected phrase in the passage. The bars are scores from 0 to 1.", 0.7, 1.52, 12, 0.32, 15, False, MUTED)
    metrics = [
        ("Recall at 5", "Right passage anywhere in the first five. 48 of 48, and 12 of 14."),
        ("Recall at 1", "Right passage is the first result. 41 of 48, and 7 of 14."),
        ("MRR", "Mean reciprocal rank. 0.915 on lecture wording, 0.648 in the student’s words."),
    ]
    for i, (title, body) in enumerate(metrics):
        x = 0.5 + i * 4.2
        card(s, x, 1.92, 4.05, 1.15)
        add_text(s, title, x + 0.18, 2.0, 3.7, 0.3, 15, True, RUST)
        add_text(s, body, x + 0.18, 2.32, 3.7, 0.62, 13, False, MUTED)
    metric_chart(s, 0.35, 3.15, 12.6, 3.75)
    footer(s, 8)
    notes(s, "About 70 seconds. This is the evaluation. A hit means the expected lecture and the expected phrase. "
             "The chart has three metrics, each from 0 to 1. Recall at 5 asks whether the right passage is in the first five: 1.00, which is 48 of 48, on lecture wording, and 0.86, which is 12 of 14, when the question is reworded. "
             "Recall at 1 asks whether it is the first result: 0.85, 41 of 48, and 0.50, 7 of 14. "
             "Mean reciprocal rank rewards a higher rank: 0.915 and 0.648. A perfect MRR would be 1. "
             "On the 14 reworded questions this leads BM25, which is first on 5, in the first five on 11, with MRR 0.534. "
             "40 of the 48 lecture-style questions are then answered from the right lecture. A question from outside the course is refused.")

    # 9
    s = new_slide(prs)
    header(s, "08", "AGAINST THE OBJECTIVES", "The page the student opens is where these results show up.")
    cards = [
        ("Find the passage", "Recall at 5 is 48 of 48 on lecture wording and 12 of 14 when the student rephrases. On that reworded set, meaning search leads BM25. The answer cites the lecture, and a caption cites the time."),
        ("Stay inside the course", "Each course has its own index. Claude sees only the passages that were retrieved. At 0.65 an outside question stops, and the page says the files do not support an answer."),
        ("Pictures, in their own index", "Slide images are embedded with CLIP and stored apart from the passage index, so a later comparison can use the same hit rule as the text search."),
    ]
    y = 1.7
    for title, body in cards:
        card(s, 0.55, y, 12.2, 1.6)
        add_text(s, title, 0.8, y + 0.18, 3.4, 1.25, 18, True, RUST, anchor=MSO_ANCHOR.MIDDLE)
        add_text(s, body, 4.4, y + 0.18, 8.05, 1.25, 16, False, INK, line=1.02)
        y += 1.72
    footer(s, 9)
    notes(s, "About 50 seconds. The retrieval objective is the chart: the lecture comes back, and it comes back more reliably than word search once the student rephrases. The citation is the lecture and the caption time. "
             "The course boundary is the separate indexes, the writer limited to retrieved passages, and the 0.65 gate. "
             "The picture index is CLIP, kept separate so it can be scored with the same hit rule. "
             "If asked about a public science check: SciQ is a separate index, 884 questions, the right paragraph first on 526 and in the top five on 765. Course answers do not use it.")

    # 10
    s = new_slide(prs)
    header(s, "09", "REMAINING WORK", "The indexes are built. These are the measurements that come next.")
    left = [
        ("Score the written reply", "The chart scores the retrieved passage. Next, score the sentence the student reads, including a refusal, against what the course files support."),
        ("Compare images with text", "Run the same questions through the CLIP slide index and the passage index, and count a hit the same way for both."),
        ("A larger reworded set", "The 14 reworded questions are the start. Write a larger set before changing the search, then score it once."),
    ]
    y = 1.7
    for title, body in left:
        card(s, 0.55, y, 12.2, 1.6)
        add_text(s, title, 0.8, y + 0.18, 3.4, 1.25, 18, True, RUST, anchor=MSO_ANCHOR.MIDDLE)
        add_text(s, body, 4.4, y + 0.18, 8.05, 1.25, 16, False, INK, line=1.02)
        y += 1.72
    footer(s, 10)
    notes(s, "About 40 seconds. Three next measurements, all on the indexes that already exist. Score the written reply, not only the retrieved passage. "
             "Compare slide images with slide text under one hit rule. Grow the reworded set and score it before changing search. Then I will show the page.")

    # 11
    s = new_slide(prs)
    header(s, "10", "THE HOMEPAGE", "This is the page a student opens.")
    pic_h = 5.15
    pic_w = pic_h * (2880 / 2560)
    pic_x, pic_y = 0.5, 1.62
    frame = shape(s, MSO_SHAPE.ROUNDED_RECTANGLE, pic_x - 0.06, pic_y - 0.06, pic_w + 0.12, pic_h + 0.12, CARD, LINE)
    frame.adjustments[0] = 0.04
    s.shapes.add_picture("slides/studyroom-home.png", Inches(pic_x), Inches(pic_y), Inches(pic_w), Inches(pic_h))
    add_text(s, "6.0001 is open", 7.15, 1.85, 5.5, 0.45, 22, False, RUST, font=HEAD)
    points = [
        ("Sidebar", "The course button changes the index. 18.404 is the other course."),
        ("Ask", "A question in the student’s words. The answer names the lecture."),
        ("Plan and Practice", "Deadlines from the calendar, then the lecture and the questions in the archive."),
        ("Progress", "Which lectures have been reviewed, stored on this computer."),
    ]
    y = 2.5
    for title, body in points:
        add_text(s, title, 7.15, y, 5.5, 0.32, 16, True, INK)
        add_text(s, body, 7.15, y + 0.32, 5.5, 0.7, 15, False, MUTED)
        y += 1.05
    footer(s, 11)
    notes(s, "About 25 seconds. This is the homepage with 6.0001 open. The sidebar is the course. "
             "The box is Ask. Below it are Plan, Practice, and Lab, then Progress. "
             "I will use this same page for the demonstration.")

    # 12
    s = new_slide(prs, dark=True)
    shape(s, MSO_SHAPE.RECTANGLE, 0, 0, 0.18, 7.5, RUST)
    add_text(s, "DEMONSTRATION", 0.95, 1.15, 11, 0.3, 14, True, SAND)
    add_text(s, "Open one course.\nAsk in your own words.\nRead the lecture and the time.", 0.95, 1.55, 11.5, 2.2, 34, False, WHITE, font=HEAD, line=0.98)
    demo = [
        "6.0001: ask “What is a function?” Read the lecture number and the caption time under the answer.",
        "18.404: ask “What is a Turing machine?” The sidebar has switched the index.",
        "Open Plan and show one deadline taken from that course’s calendar.",
    ]
    y = 4.15
    for line in demo:
        add_text(s, line, 0.95, y, 11.3, 0.42, 18, False, SAND)
        y += 0.5
    add_text(s, "Preethi Nanjunda Swamy     ·     16 December 2026", 0.95, 6.5, 11, 0.35, 16, True, WHITE)
    notes(s, "About 2 minutes. The page is http://127.0.0.1:8790, the same homepage as the previous slide. "
             "Choose 6.0001, ask what a function is, and read the lecture number and the caption time under the answer. "
             "Switch to 18.404 and ask what a Turing machine is, so the index follows the sidebar. "
             "Open Plan and point at one date from that course. Then go to the closing slide.")

    # 13
    s = new_slide(prs, dark=True)
    shape(s, MSO_SHAPE.RECTANGLE, 0, 0, 0.18, 7.5, RUST)
    add_text(s, "CONCLUSION", 0.95, 0.85, 11, 0.3, 14, True, SAND)
    add_text(s, "The lecture comes back\nwith the answer.", 0.95, 1.25, 11.5, 1.5, 36, False, WHITE, font=HEAD, line=0.98)
    closing = [
        "Studyroom answers from the files of 6.0001 and 18.404, and it names the lecture.",
        "On lecture wording, the right passage is in the first five results for all 48 questions.",
        "When the question is reworded, meaning search leads the word-search baseline.",
    ]
    y = 3.05
    for line in closing:
        add_text(s, line, 0.95, y, 11.3, 0.45, 18, False, SAND)
        y += 0.52
    add_text(s, "Thank you.", 0.95, 4.85, 11, 0.7, 40, False, WHITE, font=HEAD)
    add_text(s, "Preethi Nanjunda Swamy     ·     16 December 2026", 0.95, 5.7, 11, 0.32, 16, True, WHITE)
    add_text(s, "github.com/Preethin13/studyroom", 0.95, 6.05, 11, 0.3, 16, False, SAND)
    add_text(s, "I welcome your questions.", 0.95, 6.4, 11, 0.32, 16, False, SAND)
    notes(s, "About 30 seconds, and finish by 12 minutes. Studyroom answers from the two courses and cites the lecture. "
             "The right passage is in the first five for every lecture-style question, and meaning search leads when the student rephrases. "
             "Thank you. I welcome questions.")

    prs.save(OUT)
    print(OUT)
    for warning in WARNINGS:
        print("WARN", warning)


if __name__ == "__main__":
    build()
