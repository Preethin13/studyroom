import { useEffect, useState } from "react";

export default function Professor() {
  const [data, setData] = useState(null);
  const [note, setNote] = useState("Look again at the example in that lecture before writing the function body.");
  const [lecture, setLecture] = useState(1);
  const [error, setError] = useState("");

  function load() {
    fetch("/api/professor")
      .then((response) => response.json())
      .then(setData)
      .catch(() => setError("The local assistant is not running."));
  }

  useEffect(load, []);

  async function push(event) {
    event.preventDefault();
    await fetch("/api/professor/note", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ lecture: Number(lecture), text: note }),
    });
    load();
  }

  if (error) return <p className="error">{error}</p>;
  if (!data) return <p>Loading notes.</p>;

  return (
    <section>
      <p className="note">Missed questions, due dates, and notes stay on this computer.</p>
      <h2>Flags</h2>
      <ul className="topics">
        {data.flags.map((flag) => (
          <li key={flag}>{flag}</li>
        ))}
        {data.flags.length === 0 && <li>No deadline flag right now.</li>}
      </ul>
      <h2>Missed questions, by lecture</h2>
      {data.clusters.length === 0 && <p className="note">No missed quiz items yet.</p>}
      {data.clusters.map((row) => (
        <article key={row.number} className="miss">
          <p className="status">
            Lecture {row.number} · missed {row.missed}
          </p>
          <h3>{row.topic}</h3>
          {row.prompts.map((prompt) => (
            <p key={prompt}>{prompt}</p>
          ))}
        </article>
      ))}
      <h2>Solution requests</h2>
      <ul className="topics">
        {data.escalations.map((row) => (
          <li key={row.id}>{row.question}</li>
        ))}
        {data.escalations.length === 0 && <li>None yet.</li>}
      </ul>
      <h2>Send one note</h2>
      <form onSubmit={push}>
        <label className="place">
          Lecture
          <input value={lecture} onChange={(event) => setLecture(event.target.value)} />
        </label>
        <textarea value={note} onChange={(event) => setNote(event.target.value)} />
        <button type="submit">Save the note</button>
      </form>
      <ul className="topics">
        {data.notes.map((row) => (
          <li key={row.id}>
            Lecture {row.lecture}: {row.text}
          </li>
        ))}
      </ul>
    </section>
  );
}
