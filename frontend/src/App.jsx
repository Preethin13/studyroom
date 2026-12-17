import { useEffect, useState } from "react";
import Lab from "./Lab";
import Plan from "./Plan";
import Professor from "./Professor";
import Profile from "./Profile";
import Quiz from "./Quiz";

function citeLine(citation) {
  if (!citation) return "";
  const bits = [];
  if (citation.lecture) bits.push(`Lecture ${citation.lecture}`);
  if (citation.slide) bits.push(`slide ${citation.slide}`);
  if (citation.start) bits.push(citation.start);
  if (!bits.length && citation.title) bits.push(citation.title);
  return bits.join(", ");
}

export default function App() {
  const [page, setPage] = useState("home");
  const [scope, setScope] = useState("all");
  const [question, setQuestion] = useState("");
  const [result, setResult] = useState(null);
  const [busy, setBusy] = useState(false);
  const [report, setReport] = useState(null);
  const [starter, setStarter] = useState(null);
  const [pictures, setPictures] = useState(null);
  const [sealWord, setSealWord] = useState("");
  const [error, setError] = useState("");
  const [nudge, setNudge] = useState(null);
  const [courseId, setCourseId] = useState(() => localStorage.getItem("studyroom-course") || "6.0001");
  const [courses, setCourses] = useState([
    {
      id: "6.0001",
      number: "6.0001",
      title: "Introduction to Computer Science and Programming in Python",
      blurb: "Twelve lectures in Python, and the problem sets that follow them.",
      short: "Python",
      ready: true,
    },
    {
      id: "18.404",
      number: "18.404",
      title: "Theory of Computation",
      blurb: "Automata, computability, and complexity, from the lectures.",
      short: "Theory",
      ready: false,
    },
  ]);

  function loadNudge() {
    fetch("/api/nudge")
      .then((response) => response.json())
      .then(setNudge)
      .catch(() => setNudge(null));
  }

  useEffect(() => {
    loadNudge();
  }, [page]);

  useEffect(() => {
    fetch("/api/courses")
      .then((response) => response.json())
      .then((data) => {
        if (data.courses?.length) setCourses(data.courses);
      })
      .catch(() => {});
  }, [page]);

  const course = courses.find((item) => item.id === courseId) || courses[0];

  function chooseCourse(id) {
    setCourseId(id);
    localStorage.setItem("studyroom-course", id);
    setResult(null);
    setStarter(null);
    setPictures(null);
    setReport(null);
  }

  async function askQuestion(text, nextScope = scope) {
    const cleaned = (text || "").trim();
    if (!cleaned) return;
    setQuestion(cleaned);
    setScope(nextScope);
    setBusy(true);
    setError("");
    try {
      const response = await fetch("/api/ask", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ question: cleaned, scope: nextScope, course: courseId }),
      });
      setResult(await response.json());
      loadNudge();
    } catch {
      setError("The assistant is not open yet. Start it, then try again.");
    } finally {
      setBusy(false);
    }
  }

  async function ask(event) {
    event.preventDefault();
    askQuestion(question, scope);
  }

  async function scorePictures() {
    setBusy(true);
    setError("");
    try {
      const response = await fetch("/api/eval/pictures");
      setPictures(await response.json());
    } catch {
      setError("The assistant is not open yet. Start it, then try again.");
    } finally {
      setBusy(false);
    }
  }

  async function score() {
    setBusy(true);
    setError("");
    try {
      const response = await fetch("/api/eval");
      setReport(await response.json());
    } catch {
      setError("The assistant is not open yet. Start it, then try again.");
    } finally {
      setBusy(false);
    }
  }

  async function scoreStarter() {
    setBusy(true);
    setError("");
    try {
      const response = await fetch("/api/eval/starter");
      setStarter(await response.json());
    } catch {
      setError("The assistant is not open yet. Start it, then try again.");
    } finally {
      setBusy(false);
    }
  }

  const ideas =
    course.id === "6.0001"
      ? [
          ["What is due?", "all"],
          ["What should I review?", "all"],
          ["What is a function?", "all"],
          ["What is a loop?", "all"],
        ]
      : [
          ["What is due?", "all"],
          ["What is a finite automaton?", "all"],
          ["What is a Turing machine?", "all"],
          ["What is a regular language?", "all"],
        ];
  const pages = [
    ["home", "Home", "Start here."],
    ["ask", "Ask", "A question from class or homework."],
    ["plan", "Plan", "What is due next."],
    ["quiz", "Practice", "A few questions from class."],
    ["lab", "Lab", "Run a short program."],
    ["profile", "Progress", "Lectures to look at again."],
    ["professor", "Review", "Notes and requests for the solution."],
    ["admin", "Check", "How questions from this course were found."],
  ];
  const current = pages.find(([id]) => id === page) || pages[0];

  const study =
    course.id === "6.0001"
      ? [
          ["ask", "Ask", "Type a question from class. The answer quotes the lecture it came from."],
          ["plan", "Plan", "See the next problem set and when it is due."],
          ["quiz", "Practice", "Read the lecture you are on, or answer the class questions."],
          ["lab", "Lab", "Type a short Python program and run it."],
        ]
      : [
          ["ask", "Ask", "Type a question from the lectures. The answer quotes the lecture it came from."],
          ["plan", "Plan", "See the lecture topics and when each homework is due."],
          ["quiz", "Practice", "Review the lecture, then try the exam questions and the problem sets."],
        ];
  const track = [
    ["profile", "Progress", "See which lectures still need another look."],
    ["professor", "Review", "Notes, and any request for a finished program."],
    ["admin", "Check", "See how many class questions were found."],
  ];

  return (
    <div className="app">
      <aside>
        <button className="brand-btn" onClick={() => setPage("home")}>
          <span className="mark">S</span>
          <span className="brand-copy">
            <span className="brand">Studyroom</span>
          </span>
        </button>
        <p className="nav-label">Course</p>
        <div className="course-switch">
          {courses.map((item) => (
            <button
              type="button"
              key={item.id}
              className={item.id === course.id ? "side-course on" : "side-course"}
              onClick={() => chooseCourse(item.id)}
            >
              <span className="course-code">{item.number}</span>
              <span>{item.title}</span>
            </button>
          ))}
        </div>
        <p className="nav-label">Study</p>
        <nav>
          {pages
            .filter(([id]) =>
              (course.id === "6.0001" ? ["home", "ask", "plan", "quiz", "lab"] : ["home", "ask", "plan", "quiz"]).includes(id),
            )
            .map(([id, label]) => (
            <button key={id} className={page === id ? "on" : ""} onClick={() => setPage(id)}>
              {label}
            </button>
          ))}
        </nav>
        <p className="nav-label">Your work</p>
        <nav>
          {pages.filter(([id]) => ["profile", "professor", "admin"].includes(id)).map(([id, label]) => (
            <button key={id} className={page === id ? "on" : ""} onClick={() => setPage(id)}>
              {label}
            </button>
          ))}
        </nav>
      </aside>
      <main>
        {page !== "home" && (
          <header>
            <h1>{current[1]}</h1>
            {current[2] && <p className="lede">{current[2]}</p>}
          </header>
        )}
        {error && <p className="error">{error}</p>}

      {page === "home" ? (
        <section className="home">
          <div className="hero">
            <p className="eyebrow">{course.number}</p>
            <h1>{course.title}</h1>
            <p className="lede">
              {course.id === "6.0001"
                ? "Ask something from class, see what is due, or practice a little. I will stay inside this course."
                : "Ask something from the lectures, see what is due, or review the lecture you are on. I will stay inside this course."}
            </p>
            <form
              className="hero-ask"
              onSubmit={(event) => {
                event.preventDefault();
                const text = question.trim();
                setPage("ask");
                if (text) askQuestion(text, "all");
              }}
            >
              <input
                value={question}
                onChange={(event) => setQuestion(event.target.value)}
                placeholder="Ask about a lecture"
                aria-label="Ask about a lecture"
              />
              <button type="submit">Ask</button>
            </form>
          </div>
          {course.id === "6.0001" && nudge?.messages?.[0] && (
            <article className="nudge">
              <p className="status">Next up</p>
              <p className="answer">{nudge.messages[0]}</p>
            </article>
          )}
          <h2>Study</h2>
          <div className="feature-grid">
            {study.map(([id, label, blurb], index) => (
              <button key={id} type="button" className="feature" onClick={() => setPage(id)}>
                <span className="feature-no">{index + 1}</span>
                <strong>{label}</strong>
                <span>{blurb}</span>
              </button>
            ))}
          </div>
          <h2>Your work</h2>
          <div className="feature-grid">
            {track.map(([id, label, blurb]) => (
              <button key={id} type="button" className="feature" onClick={() => setPage(id)}>
                <strong>{label}</strong>
                <span>{blurb}</span>
              </button>
            ))}
          </div>
        </section>
      ) : page === "plan" ? (
        <Plan course={course.id} />
      ) : page === "quiz" ? (
        <Quiz course={course.id} />
      ) : page === "lab" && course.id !== "6.0001" ? (
        <p className="lede">
          The lab is for short Python programs in Introduction to Computer Science and Programming in Python. For {course.title}, ask a question from the lectures.
        </p>
      ) : page === "lab" ? (
        <Lab />
      ) : page === "profile" ? (
        <Profile course={course.id} />
      ) : page === "professor" ? (
        <Professor />
      ) : page === "ask" ? (
        <section className="ask">
          {course.id === "6.0001" && nudge &&
            nudge.messages.map((message) => (
              <article key={message} className="nudge">
                <p className="status">Reminder</p>
                <p className="answer">{message}</p>
              </article>
            ))}
          <article className="welcome">
            <h2>{result ? "Ask something else" : "What can I help with?"}</h2>
            <div className="ideas">
              {ideas.map(([text, nextScope]) => (
                <button
                  type="button"
                  key={text}
                  disabled={busy}
                  onClick={() => askQuestion(text, nextScope)}
                >
                  {text}
                </button>
              ))}
            </div>
          </article>
          {result && (
            <article className={result.supported ? "hit" : "miss"}>
              <p className="status">
                {result.socratic
                  ? "One step at a time"
                  : result.supported
                    ? "From your course"
                    : "Not in this course"}
              </p>
              <p className="answer">{result.answer}</p>
              {result.sealed && (
                <form
                  className="seal-row"
                  onSubmit={async (event) => {
                    event.preventDefault();
                    const response = await fetch("/api/tutor/commit", {
                      method: "POST",
                      headers: { "Content-Type": "application/json" },
                      body: JSON.stringify({ seal_id: result.seal_id, word: sealWord }),
                    });
                    const opened = await response.json();
                    setResult({
                      ...result,
                      sealed: false,
                      answer: opened.answer,
                      passage: opened.line,
                      citation: opened.lecture
                        ? { source_type: "speech", lecture: opened.lecture, title: `Lecture ${opened.lecture}` }
                        : null,
                    });
                    setSealWord("");
                  }}
                >
                  <input
                    value={sealWord}
                    onChange={(event) => setSealWord(event.target.value)}
                    placeholder="One word from class"
                  />
                  <button type="submit" disabled={!sealWord.trim()}>
                    Open the line
                  </button>
                </form>
              )}
              {result.steps && (
                <ol className="topics">
                  {result.steps.map((step) => (
                    <li key={step}>{step}</li>
                  ))}
                </ol>
              )}
              {result.citation && <p className="cite">{citeLine(result.citation)}</p>}
            </article>
          )}
          <form className="composer" onSubmit={ask}>
            <textarea
              value={question}
              onChange={(event) => setQuestion(event.target.value)}
              placeholder="Ask about class or homework."
            />
            <div className="composer-row">
              <button type="submit" disabled={busy || !question.trim()}>
                {busy ? "Looking" : "Ask"}
              </button>
            </div>
          </form>
        </section>
      ) : (
        <section>
          <p className="note">
            {course.number} · {course.title}. A question counts when the answer comes from the lecture that taught it.
          </p>
          {course.id !== "6.0001" ? (
            <p className="answer">
              Ask a question from the lectures. A scored question list for {course.title} is not in Studyroom yet.
            </p>
          ) : (
          <>
          <button onClick={scoreStarter} disabled={busy}>
            {busy ? "Scoring" : "Score the class questions"}
          </button>
          {starter && (
            <>
              <article>
                <p className="answer">
                  Found {starter.correct} of the {starter.total} questions.
                </p>
              </article>
              <table>
                <thead>
                  <tr>
                    <th>Question</th>
                    <th>Result</th>
                  </tr>
                </thead>
                <tbody>
                  {starter.results.map((row) => (
                    <tr key={row.id}>
                      <td>{row.question}</td>
                      <td className={row.ok ? "okline" : "badline"}>{row.ok ? "Found" : "Not found"}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </>
          )}
          <p className="note">The same questions, matched to the slide picture instead of the words.</p>
          <button onClick={scorePictures} disabled={busy}>
            {busy ? "Scoring" : "Score the slide pictures"}
          </button>
          {pictures && (
            <article>
              <p className="answer">
                {pictures.ready
                  ? `Pictures pointed at the right lecture for ${pictures.correct} of the ${pictures.total} questions.`
                  : "The slide pictures are still being prepared."}
              </p>
            </article>
          )}
          <button onClick={score} disabled={busy}>
            {busy ? "Scoring" : "Score 5 sample questions"}
          </button>
          {report && (
            <article>
              <p className="answer">
                Handled {report.summary.all.correct} of {report.summary.all.total} sample questions.
              </p>
              <p className="note">A class question should be answered. A question from outside class should not.</p>
            </article>
          )}
          </>
          )}
        </section>
      )}
      </main>
    </div>
  );
}
