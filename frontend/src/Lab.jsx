import { useState } from "react";

export default function Lab() {
  const [code, setCode] = useState("def greet(name):\n    return 'hello ' + name\n\nprint(greet('there'))\n");
  const [output, setOutput] = useState("");
  const [notes, setNotes] = useState([]);
  const [error, setError] = useState("");

  async function run(event) {
    event.preventDefault();
    setError("");
    try {
      const response = await fetch("/api/run", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ code }),
      });
      const data = await response.json();
      setOutput(data.output);
    } catch {
      setError("The local assistant is not running.");
    }
  }

  async function onFile(event) {
    const file = event.target.files?.[0];
    if (!file) return;
    const text = await file.text();
    setCode(text.slice(0, 4000));
    const response = await fetch("/api/review", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ filename: file.name, text: text.slice(0, 4000) }),
    });
    const data = await response.json();
    setNotes(data.notes || []);
  }

  return (
    <section>
      <p className="note">Type a short program and press Run. You will see what it prints.</p>
      {error && <p className="error">{error}</p>}
      <form onSubmit={run}>
        <textarea className="code" value={code} onChange={(event) => setCode(event.target.value)} />
        <button type="submit">Run</button>
      </form>
      {output && (
        <article>
          <p className="status">Output</p>
          <p className="answer">{output}</p>
        </article>
      )}
      <label className="place">
        Upload a file
        <input type="file" onChange={onFile} />
      </label>
      {notes.length > 0 && (
        <ul className="topics">
          {notes.map((note) => (
            <li key={note}>{note}</li>
          ))}
        </ul>
      )}
    </section>
  );
}
