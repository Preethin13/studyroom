import { useEffect, useState } from "react";

export default function Plan({ course = "6.0001" }) {
  const [plan, setPlan] = useState(null);
  const [error, setError] = useState("");

  function load() {
    fetch(`/api/plan?course=${course}`)
      .then((response) => response.json())
      .then(setPlan)
      .catch(() => setError("The local assistant is not running."));
  }

  useEffect(load, [course]);

  async function move(lecture) {
    await fetch("/api/place", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ lecture: Number(lecture), course }),
    });
    load();
  }

  async function mark(item, status) {
    await fetch("/api/progress", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ item_id: item.id, status }),
    });
    load();
  }

  if (error) return <p className="error">{error}</p>;
  if (!plan) return <p>Loading the course plan.</p>;

  return (
    <section>
      <p className="note">{plan.note || "This is the class plan. Mark an item done when you finish it."}</p>
      <label className="place">
        I am on lecture
        <select value={plan.place} onChange={(event) => move(event.target.value)}>
          {plan.sessions.map((row) => (
            <option key={row.number} value={row.number}>
              {row.number}
            </option>
          ))}
        </select>
      </label>

      <h2>Review before the next deadline</h2>
      <ul className="topics">
        {plan.study.topics.map((row) => (
          <li key={row.number}>
            Lecture {row.number}: {row.topic}
          </li>
        ))}
      </ul>

      <h2>Assignments and exams</h2>
      {plan.deadlines.map((item) => (
        <article key={item.id} className={item.when === "due" ? "hit" : ""}>
          <p className="status">
            {item.status === "done" ? "Done" : item.when === "due" ? "Due at this lecture" : item.when === "past" ? "Earlier lecture" : "Later"}
          </p>
          <h3>
            {item.title}
            <span>
              {" "}
              Lecture {item.session}
              {item.date ? ` · ${item.date}` : ""}
            </span>
          </h3>
          {item.problems.length > 0 && (
            <ul className="problems">
              {item.problems.map((problem) => (
                <li key={`${item.id}-${problem.number}-${problem.label}`}>
                  {problem.number}. {problem.label || `Book ${problem.book}`}
                  {problem.book && problem.label ? ` — book ${problem.book}` : ""}
                  {problem.optional ? " (do not turn in)" : ""}
                </li>
              ))}
            </ul>
          )}
          <button onClick={() => mark(item, item.status === "done" ? "todo" : "done")}>
            {item.status === "done" ? "Mark not done" : "Mark done"}
          </button>
        </article>
      ))}

      <h2>How the work is weighted</h2>
      <div className="summary">
        {plan.grading.map((row) => (
          <div key={row.activity}>
            <strong>{row.weight}</strong>
            <span>{row.activity}</span>
          </div>
        ))}
      </div>
      {course === "6.0001" && plan.attempts.length > 0 && (
        <>
          <h2>Quiz attempts</h2>
          <ul className="topics">
            {plan.attempts.map((row) => (
              <li key={row.id}>
                {row.kind}: {row.score}/{row.total}
              </li>
            ))}
          </ul>
        </>
      )}
    </section>
  );
}
