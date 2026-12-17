const NAMES = {
  B1: ["Transcript", "Speech only"],
  B2: ["Transcript + slide text", "Speech and the words on the page"],
  M: ["Transcript + slide text + images", "The page image is searched too"],
};

const SAMPLES = [
  "What is nondeterminism in this lecture?",
  "What percent of the grade are problem sets, and what is the late penalty?",
  "Which recitation times does check-in 2.4 list?",
  "What is the capital of France?",
];

const question = document.querySelector("#question");
const status = document.querySelector("#status");
const results = document.querySelector("#results");
const scores = document.querySelector("#scores");
const chips = document.querySelector("#chips");

function esc(value) {
  return String(value ?? "").replace(/[&<>"]/g, (ch) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[ch]));
}

function pct(block) {
  if (!block || block.rate == null) return "—";
  return `${Math.round(block.rate * 100)}%`;
}

function renderAnswers(answers) {
  results.innerHTML = answers.map((item) => {
    const [title, blurb] = NAMES[item.system];
    const cite = item.citation
      ? `<div class="cite">
          <img src="${item.citation.image}" alt="" />
          <p><strong>Slide ${esc(item.citation.slide)} · ${esc(item.citation.title)}</strong>
          <span class="meta">${item.citation.time ? item.citation.time : "No recording time for this page"} · ${item.citation.kind === "slide_text" ? "slide text" : item.citation.kind}</span></p>
        </div>`
      : "";
    const hits = (item.hits || []).map((hit) =>
      `<li><span>${esc(hit.slide)}. ${esc(hit.title)}</span><span>${esc((hit.via || []).join(", "))}</span></li>`
    ).join("");
    const imageNote = item.system === "M" && !item.image_index
      ? `<p class="meta">${item.image_error ? "Image index is not available, so this column used text only." : "Image index is still loading."}</p>`
      : "";
    return `<article class="card system">
      <p class="tag">${item.system}</p>
      <h2>${title}</h2>
      <p class="meta">${blurb}</p>
      <p class="answer">${esc(item.answer)}</p>
      ${cite}
      ${imageNote}
      ${hits ? `<ul class="hits">${hits}</ul>` : ""}
    </article>`;
  }).join("");
}

async function ask(text) {
  status.textContent = "Searching the lecture…";
  document.querySelector("#ask button[type=submit]").disabled = true;
  try {
    const response = await fetch("/api/ask", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ question: text }),
    });
    const payload = await response.json();
    renderAnswers(payload.answers || []);
    const image = (payload.answers || []).find((item) => item.system === "M");
    status.textContent = image && image.image_index ? `Image index: ${image.image_index}` : "";
  } catch (err) {
    status.textContent = "The question did not go through.";
  } finally {
    document.querySelector("#ask button[type=submit]").disabled = false;
  }
}

function renderScores(payload) {
  const systems = ["B1", "B2", "M"];
  const head = systems.map((name) => `<th>${name}</th>`).join("");
  const row = (label, key) => `<tr><th>${label}</th>${systems.map((name) => `<td>${pct(payload.by_system[name][key])}</td>`).join("")}</tr>`;
  const types = ["definition", "diagram", "table"];
  const typeRows = types.map((kind) => {
    const cells = systems.map((name) => {
      const block = payload.by_type[name][kind];
      return `<td>Hit ${pct(block.hit1)} · Answer ${pct(block.answer)}</td>`;
    }).join("");
    return `<tr><th>${kind}</th>${cells}</tr>`;
  }).join("");
  const image = payload.image_index ? `Image index: ${payload.image_index}.` : "Image index was not used.";
  scores.classList.remove("hidden");
  scores.innerHTML = `
    <p class="tag">LABELED QUESTIONS</p>
    <h2>Same questions, three systems</h2>
    <p class="note">${image} Hit@1 and Recall@5 count the slide even when the answer is withheld. Citation and answer count only a reply that names a correct slide. Off-topic questions should be withheld.</p>
    <table>
      <thead><tr><th></th>${head}</tr></thead>
      <tbody>
        ${row("Hit@1", "hit1")}
        ${row("Recall@5", "recall5")}
        ${row("Citation", "citation")}
        ${row("Answer", "answer")}
        ${row("Withheld, on topic", "false_refuse")}
        ${row("Withheld, off topic", "true_refuse")}
      </tbody>
    </table>
    <table>
      <thead><tr><th>By question type</th>${head}</tr></thead>
      <tbody>${typeRows}</tbody>
    </table>`;
}

chips.innerHTML = SAMPLES.map((text) => `<button class="chip" type="button">${text}</button>`).join("");
chips.addEventListener("click", (event) => {
  const button = event.target.closest("button");
  if (!button) return;
  question.value = button.textContent;
  ask(button.textContent);
});

document.querySelector("#ask").addEventListener("submit", (event) => {
  event.preventDefault();
  ask(question.value);
});

document.querySelector("#score").addEventListener("click", async () => {
  status.textContent = "Scoring the labeled set…";
  document.querySelector("#score").disabled = true;
  try {
    const response = await fetch("/api/eval");
    renderScores(await response.json());
    status.textContent = "";
  } catch (err) {
    status.textContent = "The score did not come back.";
  } finally {
    document.querySelector("#score").disabled = false;
  }
});

fetch("/api/meta").then((response) => response.json()).then((meta) => {
  document.querySelector("#source").textContent =
    `${meta.title}, ${meta.course}. ${meta.source}. ${meta.slides} slides. This public lecture stands in until a Canvas week is chosen.`;
});
