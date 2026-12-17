import { useEffect, useState } from "react";

function Result({ graded }) {
  if (!graded) return null;
  return (
    <article className="hit">
      <p className="status">
        {graded.score}/{graded.total}
      </p>
      {graded.results.map((row) => (
        <p key={row.id} className={row.ok ? "okline" : "badline"}>
          {row.prompt} Your answer: {row.choice || "blank"}. Marked answer: {row.answer}.
          {row.reason ? ` ${row.reason}` : ""}
        </p>
      ))}
    </article>
  );
}

export default function Quiz({ course = "6.0001" }) {
  const [mode, setMode] = useState("study");
  const [card, setCard] = useState(null);
  const [lectures, setLectures] = useState([]);
  const [lecture, setLecture] = useState(1);
  const [checkins, setCheckins] = useState(null);
  const [quizChoices, setQuizChoices] = useState({});
  const [quizGraded, setQuizGraded] = useState(null);
  const [finalSet, setFinalSet] = useState(null);
  const [choices, setChoices] = useState({});
  const [graded, setGraded] = useState(null);
  const [toc, setToc] = useState(null);
  const [tocChoices, setTocChoices] = useState({});
  const [tocGraded, setTocGraded] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    setMode("study");
    setCard(null);
    fetch(`/api/study?course=${course}`)
      .then((response) => response.json())
      .then(setCard)
      .catch(() => setError("The local assistant is not running."));
  }, [course]);

  async function markReviewed() {
    const response = await fetch("/api/study", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ course }),
    });
    setCard(await response.json());
  }

  useEffect(() => {
    if (course !== "6.0001") return;
    fetch("/api/quiz/lectures")
      .then((response) => response.json())
      .then((data) => {
        setLectures(data.lectures);
        if (data.lectures.length) setLecture(data.lectures[0].lecture);
      })
      .catch(() => setError("The local assistant is not running."));
  }, []);

  async function loadCheckins(number) {
    setLecture(number);
    setQuizChoices({});
    setQuizGraded(null);
    const response = await fetch(`/api/quiz/checkins?lecture=${number}`);
    setCheckins(await response.json());
  }

  async function submitQuiz(event) {
    event.preventDefault();
    const answers = checkins.items.map((question) => ({
      id: question.id,
      choice: quizChoices[question.id] || "",
    }));
    const response = await fetch("/api/quiz/checkins", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ answers }),
    });
    setQuizGraded(await response.json());
  }

  async function ensureToc() {
    if (toc) return toc;
    const response = await fetch("/api/quiz/toc");
    const data = await response.json();
    setToc(data);
    return data;
  }

  async function submitToc(event) {
    event.preventDefault();
    const answers = toc.questions.map((question) => ({
      id: question.id,
      choice: tocChoices[question.id] || "",
    }));
    const response = await fetch("/api/quiz/toc", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ answers }),
    });
    setTocGraded(await response.json());
  }

  async function startFinal() {
    setGraded(null);
    setChoices({});
    const response = await fetch("/api/quiz/final");
    setFinalSet(await response.json());
  }

  async function submitFinal(event) {
    event.preventDefault();
    const answers = finalSet.questions.map((question) => ({
      id: question.id,
      choice: choices[question.id] || "",
    }));
    const response = await fetch("/api/quiz/final", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ answers }),
    });
    setGraded(await response.json());
  }

  return (
    <section>
      {error && <p className="error">{error}</p>}
      <div className="scopes">
        <button type="button" className={mode === "study" ? "on" : ""} onClick={() => setMode("study")}>
          This lecture
        </button>
        {course === "18.404" && (
          <>
            <button
              type="button"
              className={mode === "questions" ? "on" : ""}
              onClick={async () => {
                await ensureToc();
                setMode("questions");
              }}
            >
              Questions
            </button>
            <button
              type="button"
              className={mode === "sets" ? "on" : ""}
              onClick={async () => {
                await ensureToc();
                setMode("sets");
              }}
            >
              Problem sets
            </button>
          </>
        )}
        {course === "6.0001" && (
          <>
            <button type="button" className={mode === "final" ? "on" : ""} onClick={() => setMode("final")}>
              Longer practice
            </button>
            <button type="button" className={mode === "checkin" ? "on" : ""} onClick={() => setMode("checkin")}>
              Short quiz
            </button>
          </>
        )}
      </div>

      {mode === "study" ? (
        <>
          <p className="note">
            Read the lecture you are on. Mark it reviewed when you have. Progress keeps that record, and the plan keeps what is due.
          </p>
          {!card ? (
            <p>Loading this lecture.</p>
          ) : (
            <article className={card.reviewed ? "hit" : ""}>
              <p className="status">{card.reviewed ? "Reviewed" : "To study"}</p>
              <h3>
                Lecture {card.lecture}
                {card.topic ? `: ${card.topic}` : ""}
              </h3>
              {card.passage ? <p className="answer">{card.passage}</p> : <p className="note">This session has no lecture passage in the files.</p>}
              {card.source && <p className="cite">{card.source}</p>}
              {card.next && (
                <p className="note">
                  Next on the plan: {card.next.title}, at lecture {card.next.session}.
                </p>
              )}
              <button type="button" onClick={markReviewed} disabled={card.reviewed}>
                {card.reviewed ? "Reviewed" : `Mark lecture ${card.lecture} reviewed`}
              </button>
            </article>
          )}
        </>
      ) : mode === "questions" && toc ? (
        <>
          <p className="note">{toc.note}</p>
          <form onSubmit={submitToc}>
            {toc.questions.map((question, index) => (
              <article key={question.id}>
                <h3>
                  {index + 1}. {question.prompt}
                </h3>
                <div className="scopes">
                  {question.choices.map((choice) => (
                    <button
                      type="button"
                      key={choice}
                      className={tocChoices[question.id] === choice ? "on" : ""}
                      onClick={() => setTocChoices({ ...tocChoices, [question.id]: choice })}
                    >
                      {choice}
                    </button>
                  ))}
                </div>
              </article>
            ))}
            <button type="submit">Score these questions</button>
          </form>
          <Result graded={tocGraded} />
        </>
      ) : mode === "sets" && toc ? (
        <>
          <p className="note">
            Each line is the problem named on that problem set. The full wording is in Sipser, second edition, the edition named on the set.
          </p>
          {toc.sets.map((set) => (
            <article key={set.title}>
              <h3>
                {set.title}
                <span> Lecture {set.lecture}</span>
              </h3>
              <ul className="topics">
                {set.items.map((item) => (
                  <li key={item}>{item}</li>
                ))}
              </ul>
            </article>
          ))}
        </>
      ) : mode === "final" ? (
        <>
          <p className="note">
            A few practice questions drawn from across the lectures. The score uses the choice already marked in the materials.
          </p>
          <button onClick={startFinal}>New set</button>
          {finalSet && (
            <form onSubmit={submitFinal}>
              {finalSet.questions.map((question, index) => (
                <article key={question.id}>
                  <h3>
                    {index + 1}. {question.prompt}
                  </h3>
                  <div className="scopes">
                    {question.choices.map((choice) => (
                      <button
                        type="button"
                        key={choice}
                        className={choices[question.id] === choice ? "on" : ""}
                        onClick={() => setChoices({ ...choices, [question.id]: choice })}
                      >
                        {choice}
                      </button>
                    ))}
                  </div>
                </article>
              ))}
              <button type="submit">Score this set</button>
            </form>
          )}
          <Result graded={graded} />
        </>
      ) : (
        <>
          <p className="note">
            One lecture at a time. The score uses the choice already marked in the materials.
          </p>
          <label className="place">
            Lecture
            <select value={lecture} onChange={(event) => loadCheckins(Number(event.target.value))}>
              {lectures.map((row) => (
                <option key={row.lecture} value={row.lecture}>
                  {row.lecture} ({row.count})
                </option>
              ))}
            </select>
          </label>
          <button onClick={() => loadCheckins(lecture)}>Load this lecture</button>
          {checkins && (
            <form onSubmit={submitQuiz}>
              {checkins.items.map((question, index) => (
                <article key={question.id}>
                  <h3>
                    {index + 1}. {question.prompt}
                  </h3>
                  <div className="scopes">
                    {question.choices.map((choice) => (
                      <button
                        type="button"
                        key={choice}
                        className={quizChoices[question.id] === choice ? "on" : ""}
                        onClick={() => setQuizChoices({ ...quizChoices, [question.id]: choice })}
                      >
                        {choice}
                      </button>
                    ))}
                  </div>
                </article>
              ))}
              <button type="submit">Score this quiz</button>
            </form>
          )}
          <Result graded={quizGraded} />
        </>
      )}
    </section>
  );
}
