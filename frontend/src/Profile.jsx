import { useEffect, useState } from "react";

export default function Profile({ course = "6.0001" }) {
  const [data, setData] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    fetch(`/api/profile?course=${course}`)
      .then((response) => response.json())
      .then(setData)
      .catch(() => setError("The local assistant is not running."));
  }, [course]);

  if (error) return <p className="error">{error}</p>;
  if (!data) return <p>Loading the profile.</p>;

  return (
    <section>
      <p className="note">{data.style}</p>
      {data.lectures.map((row) => (
        <article key={row.number} className={row.state === "gap" ? "miss" : ""}>
          <p className="status">
            {row.state === "gap" ? "Needs work" : row.state === "steady" ? "Practiced" : row.state === "reviewed" ? "Reviewed" : "Not yet"}
          </p>
          <h3>
            Lecture {row.number}
            <span> {row.topic}</span>
          </h3>
          {(row.correct > 0 || row.missed > 0) && (
            <p className="cite">
              Correct {row.correct} · Missed {row.missed}
            </p>
          )}
          {row.prompts.map((prompt) => (
            <p key={prompt} className="answer">
              {prompt}
            </p>
          ))}
        </article>
      ))}
    </section>
  );
}
