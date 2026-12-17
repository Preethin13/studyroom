# Course files

Studyroom answers from these files. The search code is in `backend/` and `ingestion/`.

These materials come from MIT OpenCourseWare. They remain under the Creative Commons Attribution-NonCommercial-ShareAlike 4.0 International license that OpenCourseWare published them with. Please keep the attribution if you share them.

## 6.0001 — Introduction to Computer Science and Programming in Python

Fall 2016. Instructors: Ana Bell, Eric Grimson, and John Guttag.

Source: [ocw.mit.edu/courses/6-0001-introduction-to-computer-science-and-programming-in-python-fall-2016](https://ocw.mit.edu/courses/6-0001-introduction-to-computer-science-and-programming-in-python-fall-2016/)

| Path | Contents |
| --- | --- |
| `6.0001/processed/` | One JSON file per lecture. Captions and slide text, already split into passages. |
| `6.0001/assignments/` | Problem sets 0 through 5, as published on OpenCourseWare. |
| `6.0001/plan.json` | The Fall 2016 week-by-week plan the Plan page reads. |

Quiz 1 and the final exam are named in the syllabus. They are not in the OpenCourseWare download, so they are not in this folder.

## 18.404 / 6.840 — Theory of Computation

Fall 2020. Instructor: Michael Sipser.

Source: [ocw.mit.edu/courses/18-404j-theory-of-computation-fall-2020](https://ocw.mit.edu/courses/18-404j-theory-of-computation-fall-2020/)

| Path | Contents |
| --- | --- |
| `18.404/captions/` | English captions that shipped with the lecture recordings. |
| `18.404/slides/` | One PDF per lecture. |
| `18.404/processed/` | The same lectures, cleaned into passages for the index. |
| `18.404/assignments/` | Problem sets and exams as published on OpenCourseWare. |
| `18.404/plan.json` | The Fall 2020 plan, including the grading weights the Plan page shows. |

Lecture videos and the mirrored course website are not in this repository. Both can be downloaded again from the course page. The text index uses captions and slide text only. It does not include solution PDFs as passages.

`prepare_60001.py` and `preprocess.py` are the scripts that turned the downloads into the `processed/` JSON files.
