// Builds reports/Course_Assistant_RAG.pptx  (run: node scripts/build_deck.js)
const path = require("path");
const pptxgen = require("pptxgenjs");

const OUT = path.join(__dirname, "..", "reports", "Course_Assistant_RAG.pptx");

const THEME = {
  name: "Course Assistant",
  headFontFace: "Cambria",
  bodyFontFace: "Calibri",
  colors: {
    dk1: "1B2A2F", lt1: "FFFFFF", dk2: "123C3A", lt2: "EDF4F1",
    accent1: "1F8A70", accent2: "E0A030", accent3: "3E7CB1",
    accent4: "C8553D", accent5: "6B8F71", accent6: "8A8D91",
    hlink: "1F8A70", folHlink: "6B8F71",
  },
};
const HEX = THEME.colors;

const pres = new pptxgen();
pres.layout = "LAYOUT_16x9"; // 10 x 5.625 in
pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
pres.title = "Course Assistant: citation-first RAG for MIT 6.0001";
pres.author = "Preet";
const C = pres.SchemeColor;

// ---- layouts -------------------------------------------------------------
pres.defineSlideMaster({
  title: "TITLE_DARK",
  background: { color: C.text2 },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: 0.7, y: 1.5, w: 8.6, h: 1.5, fontFace: "Cambria", fontSize: 40, bold: true, color: C.background1, valign: "bottom", margin: 0 }, text: "" } },
    { placeholder: { options: { name: "body", type: "body", x: 0.7, y: 3.2, w: 8.6, h: 1.0, fontSize: 18, color: C.background2, valign: "top", margin: 0 }, text: "" } },
  ],
});
pres.defineSlideMaster({
  title: "CONTENT_LIGHT",
  background: { color: C.background1 },
  slideNumber: { x: 9.2, y: 5.2, w: 0.5, h: 0.3, fontFace: "Calibri", fontSize: 10, color: C.accent6, align: "right" },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: 0.5, y: 0.3, w: 9.0, h: 0.8, fontFace: "Cambria", fontSize: 32, bold: true, color: C.text2, valign: "middle", margin: 0 }, text: "" } },
  ],
});

const shadow = () => ({ type: "outer", color: "000000", opacity: 0.12, blur: 6, offset: 2, angle: 90 });

function content(section, title, notes) {
  const s = pres.addSlide({ masterName: "CONTENT_LIGHT", sectionTitle: section });
  s.addText(title, { placeholder: "title" });
  if (notes) s.addNotes(notes);
  return s;
}

// ---- 1. title ------------------------------------------------------------
pres.addSection({ title: "Intro" });
{
  const s = pres.addSlide({ masterName: "TITLE_DARK", sectionTitle: "Intro" });
  s.addText("Course Assistant", { placeholder: "title" });
  s.addText("A citation-first RAG assistant for MIT 6.0001, built to answer from course files or say it cannot.", { placeholder: "body" });
  s.addNotes("Introduce the project: a local assistant over the 6.0001 course files. Every answer cites its source, and when the files do not support an answer it says so.");
}

// ---- 2. goal ---------------------------------------------------------------
{
  const s = content("Intro", "What it has to do",
    "Three rules define the product: answer only from local files, always cite, refuse honestly. The independent-study question sits on top: do slide images improve retrieval over speech and slide text?");
  const cards = [
    ["1", "Answer from the files", "Lecture speech, slide text, problem sets, papers and notes on this computer."],
    ["2", "Always cite", "Lecture and timestamp, or slide number, or the file itself."],
    ["3", "Refuse honestly", "If the files do not support an answer, say so in plain words."],
  ];
  cards.forEach(([n, head, body], i) => {
    const x = 0.5 + i * 3.1;
    s.addShape(pres.ShapeType.roundRect, { x, y: 1.5, w: 2.8, h: 2.55, rectRadius: 0.12, fill: { color: C.background2 }, line: { color: C.background2 }, shadow: shadow(), objectName: `Card ${n}` });
    s.addShape(pres.ShapeType.ellipse, { x: x + 0.25, y: 1.75, w: 0.6, h: 0.6, fill: { color: C.accent1 }, line: { color: C.accent1 }, objectName: `Badge ${n}` });
    s.addText(n, { x: x + 0.25, y: 1.75, w: 0.6, h: 0.6, align: "center", valign: "middle", fontSize: 20, bold: true, color: C.background1, margin: 0, isTextBox: true, objectName: `Badge number ${n}` });
    s.addText(head, { x: x + 0.25, y: 2.5, w: 2.3, h: 0.45, fontSize: 18, bold: true, color: C.text2, margin: 0, isTextBox: true, objectName: `Card head ${n}` });
    s.addText(body, { x: x + 0.25, y: 2.95, w: 2.3, h: 1.0, fontSize: 14, color: C.text1, margin: 0, valign: "top", isTextBox: true, objectName: `Card body ${n}` });
  });
  s.addText([
    { text: "The study question: ", options: { bold: true, color: C.accent1 } },
    { text: "do slide images improve retrieval over speech and slide text?", options: { color: C.text1 } },
  ], { x: 0.5, y: 4.4, w: 9.0, h: 0.5, fontSize: 16, margin: 0, isTextBox: true, objectName: "Study question" });
}

// ---- 3. pipeline -------------------------------------------------------------
pres.addSection({ title: "Design" });
{
  const s = content("Design", "How a question becomes an answer",
    "Walk left to right. The question is embedded locally with BGE, FAISS finds the closest passages, a cosine gate decides whether to answer at all, and only then does Claude write the answer from the passages. Without a key, or on any error, the best passage is quoted instead.");
  const steps = [
    ["Question", "Typed in the web UI"],
    ["Embed", "Local BGE-small"],
    ["Search", "FAISS, top 4 of 1,452"],
    ["Gate", "Cosine ≥ 0.65"],
    ["Answer", "Claude, with [n] cites"],
  ];
  const w = 1.6, gap = 0.25;
  steps.forEach(([head, body], i) => {
    const x = 0.5 + i * (w + gap);
    const hot = i === 3;
    s.addShape(pres.ShapeType.roundRect, { x, y: 1.55, w, h: 1.55, rectRadius: 0.1, fill: { color: hot ? C.accent2 : C.text2 }, line: { color: hot ? C.accent2 : C.text2 }, shadow: shadow(), objectName: `Step ${i + 1}` });
    s.addText(head, { x: x + 0.1, y: 1.7, w: w - 0.2, h: 0.45, fontSize: 18, bold: true, color: hot ? C.text1 : C.background1, align: "center", margin: 0, isTextBox: true, objectName: `Step head ${i + 1}` });
    s.addText(body, { x: x + 0.1, y: 2.2, w: w - 0.2, h: 0.8, fontSize: 14, color: hot ? C.text1 : C.background2, align: "center", valign: "top", margin: 0, isTextBox: true, objectName: `Step body ${i + 1}` });
    if (i < steps.length - 1) {
      s.addShape(pres.ShapeType.rightArrow, { x: x + w + 0.02, y: 2.17, w: 0.21, h: 0.3, fill: { color: C.accent6 }, line: { color: C.accent6 }, objectName: `Arrow ${i + 1}` });
    }
  });
  s.addShape(pres.ShapeType.roundRect, { x: 0.5, y: 3.55, w: 4.35, h: 1.2, rectRadius: 0.1, fill: { color: C.background2 }, line: { color: C.background2 }, objectName: "Refuse box" });
  s.addText([
    { text: "Below the gate", options: { bold: true, color: C.accent4, breakLine: true } },
    { text: "“The course files do not support an answer to that.”", options: { color: C.text1 } },
  ], { x: 0.7, y: 3.65, w: 3.95, h: 1.0, fontSize: 14, margin: 0, valign: "middle", isTextBox: true, objectName: "Refuse text" });
  s.addShape(pres.ShapeType.roundRect, { x: 5.15, y: 3.55, w: 4.35, h: 1.2, rectRadius: 0.1, fill: { color: C.background2 }, line: { color: C.background2 }, objectName: "Fallback box" });
  s.addText([
    { text: "No API key, or the model call fails", options: { bold: true, color: C.accent1, breakLine: true } },
    { text: "Quote the best passage with its citation. Nothing leaves the computer.", options: { color: C.text1 } },
  ], { x: 5.35, y: 3.65, w: 3.95, h: 1.0, fontSize: 14, margin: 0, valign: "middle", isTextBox: true, objectName: "Fallback text" });
}

// ---- 4. data -------------------------------------------------------------------
{
  const s = content("Design", "What it searches",
    "1,452 chunks in SQLite: 960 lecture-speech passages, 396 slides, plus assignments, papers, code and notes. Each chunk is embedded together with its title, which measurably improved retrieval of reworded questions.");
  s.addChart(pres.charts.BAR, [{
    name: "Chunks",
    labels: ["Speech", "Slides", "Assignments", "Papers", "Code", "Other"],
    values: [960, 396, 63, 16, 11, 6],
  }], {
    x: 0.5, y: 1.3, w: 5.9, h: 3.8, barDir: "bar", chartColors: [HEX.accent1],
    showTitle: true, title: "Chunks by source type", titleFontSize: 14, titleColor: HEX.dk2, titleFontFace: "+mn-lt",
    showValue: true, dataLabelPosition: "outEnd", dataLabelFontSize: 12, dataLabelColor: HEX.dk1, dataLabelFontFace: "+mn-lt",
    catAxisLabelColor: HEX.dk1, catAxisLabelFontSize: 12, catAxisLabelFontFace: "+mn-lt", catAxisOrientation: "maxMin",
    valAxisHidden: true, valGridLine: { style: "none" }, catGridLine: { style: "none" }, showLegend: false,
  });
  const stats = [["1,452", "chunks indexed"], ["12", "lectures covered"], ["134 MB", "local embedding model"]];
  stats.forEach(([big, small], i) => {
    const y = 1.45 + i * 1.2;
    s.addShape(pres.ShapeType.roundRect, { x: 6.8, y, w: 2.7, h: 1.0, rectRadius: 0.1, fill: { color: C.background2 }, line: { color: C.background2 }, objectName: `Stat card ${i + 1}` });
    s.addText(big, { x: 6.95, y: y + 0.05, w: 2.4, h: 0.55, fontSize: 28, bold: true, fontFace: "Cambria", color: C.accent1, margin: 0, isTextBox: true, objectName: `Stat number ${i + 1}` });
    s.addText(small, { x: 6.95, y: y + 0.58, w: 2.4, h: 0.32, fontSize: 14, color: C.text1, margin: 0, isTextBox: true, objectName: `Stat label ${i + 1}` });
  });
}

// ---- 5. stack --------------------------------------------------------------------
{
  const s = content("Design", "The stack",
    "Everything runs locally except the optional Claude call. Embeddings use BGE through plain transformers, vectors live in an exact FAISS index, and Claude is only the writer.");
  const head = (t) => ({ text: t, options: { bold: true, color: HEX.lt1, fill: { color: HEX.dk2 }, fontFace: "Calibri", fontSize: 14 } });
  const cell = (t, bold) => ({ text: t, options: { bold: !!bold, color: HEX.dk1, fontSize: 14, fontFace: "Calibri" } });
  const rows = [
    [head("Stage"), head("Technology")],
    [cell("Embeddings", true), cell("BAAI/bge-small-en-v1.5, local, 384 dimensions")],
    [cell("Vector index", true), cell("FAISS IndexFlatIP, exact cosine search")],
    [cell("Answer model", true), cell("Claude API, passage-only prompt, [n] citations")],
    [cell("Backend", true), cell("FastAPI, SQLite chunk store")],
    [cell("Frontend", true), cell("React with Vite")],
    [cell("Quality", true), cell("pytest, ruff, GitHub Actions, Docker")],
  ];
  s.addTable(rows, {
    x: 0.5, y: 1.4, w: 9.0, colW: [2.2, 6.8], rowH: 0.52, border: { type: "solid", pt: 0.5, color: "D5E0DC" },
    fill: { color: HEX.lt1 }, valign: "middle", margin: [0, 0.12, 0, 0.12], objectName: "Stack table",
  });
}

// ---- 6. engineering ------------------------------------------------------------------
pres.addSection({ title: "Build" });
{
  const s = content("Build", "Built to professional standards",
    "The prototype had no tests, no packaging and a README for the wrong course. I gave it its own git repo, a proper gitignore, packaging, a Makefile, 32 tests, lint, CI and a Docker image. Secrets come from the environment or a gitignored .env and are never logged.");
  const items = [
    ["32", "automated tests", "Real progress data is never touched"],
    ["CI", "lint, tests, frontend build", "GitHub Actions on every push"],
    ["Env", "secrets via .env", "API key never logged or returned"],
    ["Box", "Docker image", "Bakes in the model, non-root user"],
  ];
  items.forEach(([big, head, sub], i) => {
    const x = 0.5 + (i % 2) * 4.6, y = 1.4 + Math.floor(i / 2) * 1.8;
    s.addShape(pres.ShapeType.roundRect, { x, y, w: 4.4, h: 1.6, rectRadius: 0.12, fill: { color: C.background2 }, line: { color: C.background2 }, shadow: shadow(), objectName: `Build card ${i + 1}` });
    s.addShape(pres.ShapeType.ellipse, { x: x + 0.25, y: y + 0.4, w: 0.8, h: 0.8, fill: { color: C.accent1 }, line: { color: C.accent1 }, objectName: `Build badge ${i + 1}` });
    s.addText(big, { x: x + 0.25, y: y + 0.4, w: 0.8, h: 0.8, align: "center", valign: "middle", fontSize: 16, bold: true, color: C.background1, margin: 0, isTextBox: true, objectName: `Build badge text ${i + 1}` });
    s.addText(head, { x: x + 1.25, y: y + 0.35, w: 3.0, h: 0.45, fontSize: 18, bold: true, color: C.text2, margin: 0, isTextBox: true, objectName: `Build head ${i + 1}` });
    s.addText(sub, { x: x + 1.25, y: y + 0.82, w: 3.0, h: 0.5, fontSize: 14, color: C.text1, margin: 0, valign: "top", isTextBox: true, objectName: `Build sub ${i + 1}` });
  });
}

// ---- 7. retrieval chart ------------------------------------------------------------------
pres.addSection({ title: "Results" });
{
  const s = content("Results", "Dense wins on reworded questions",
    "Mean reciprocal rank against the old BM25 baseline. On near-verbatim questions BM25 is still slightly better at rank one, but on reworded questions dense retrieval is clearly ahead, and it answers all 14 where BM25 answered none. The reworded set is small and hand-written, so treat it as indicative.");
  s.addChart(pres.charts.BAR, [
    { name: "BM25 baseline", labels: ["Near-verbatim (48)", "Reworded (14)"], values: [0.973, 0.534] },
    { name: "Dense (BGE + FAISS)", labels: ["Near-verbatim (48)", "Reworded (14)"], values: [0.915, 0.648] },
  ], {
    x: 0.5, y: 1.3, w: 5.9, h: 3.8, barDir: "col", barGrouping: "clustered", chartColors: [HEX.accent6, HEX.accent1],
    showTitle: true, title: "Mean reciprocal rank (higher is better)", titleFontSize: 14, titleColor: HEX.dk2, titleFontFace: "+mn-lt",
    showValue: true, dataLabelPosition: "outEnd", dataLabelFontSize: 12, dataLabelColor: HEX.dk1, dataLabelFontFace: "+mn-lt", dataLabelFormatCode: "0.00",
    catAxisLabelColor: HEX.dk1, catAxisLabelFontSize: 12, catAxisLabelFontFace: "+mn-lt",
    valAxisLabelColor: HEX.dk1, valAxisLabelFontSize: 12, valAxisLabelFontFace: "+mn-lt", valAxisMaxVal: 1.1, valAxisMinVal: 0,
    valGridLine: { color: "D5E0DC", size: 0.5 }, catGridLine: { style: "none" },
    showLegend: true, legendPos: "b", legendFontSize: 12, legendColor: HEX.dk1, legendFontFace: "+mn-lt",
  });
  s.addShape(pres.ShapeType.roundRect, { x: 6.8, y: 1.45, w: 2.7, h: 1.75, rectRadius: 0.1, fill: { color: C.text2 }, line: { color: C.text2 }, objectName: "Answered card" });
  s.addText("14 / 14", { x: 6.95, y: 1.55, w: 2.4, h: 0.7, fontSize: 36, bold: true, fontFace: "Cambria", color: C.accent2, margin: 0, isTextBox: true, objectName: "Answered number" });
  s.addText("reworded questions answered, versus 0 / 14 for BM25", { x: 6.95, y: 2.25, w: 2.4, h: 0.85, fontSize: 14, color: C.background1, margin: 0, valign: "top", isTextBox: true, objectName: "Answered label" });
  s.addText("Right passage in the top 5 for every near-verbatim question.", { x: 6.8, y: 3.5, w: 2.7, h: 1.0, fontSize: 14, color: C.text1, margin: 0, valign: "top", isTextBox: true, objectName: "Recall note" });
}

// ---- 8. end to end table -----------------------------------------------------------------------
{
  const s = content("Results", "The honest trade-off",
    "Under the strict gold and starter checks, retrieval plus a similarity gate scores lower than BM25 with its word-overlap gate. A similarity score cannot tell on-topic from answers-the-question. I reported this rather than loosening the checks. A NOT_SUPPORTED reply should help but is unmeasured without an API key.");
  const head = (t) => ({ text: t, options: { bold: true, color: HEX.lt1, fill: { color: HEX.dk2 }, fontFace: "Calibri", fontSize: 14, align: "center" } });
  const headL = (t) => ({ text: t, options: { bold: true, color: HEX.lt1, fill: { color: HEX.dk2 }, fontFace: "Calibri", fontSize: 14 } });
  const c = (t, o = {}) => ({ text: t, options: Object.assign({ color: HEX.dk1, fontSize: 14, fontFace: "Calibri", align: "center" }, o) });
  const label = (t) => c(t, { align: "left", bold: true });
  const good = { bold: true, color: HEX.accent1 };
  const bad = { bold: true, color: HEX.accent4 };
  const rows = [
    [headL("End-to-end check"), head("BM25"), head("Dense")],
    [label("Gold questions"), c("15 / 15", good), c("11 / 15", bad)],
    [label("Starter questions"), c("46 / 48", good), c("40 / 48", bad)],
    [label("Reworded answered"), c("0 / 14", bad), c("14 / 14", good)],
    [label("Off-topic refused"), c("5 / 5", good), c("5 / 5", good)],
  ];
  s.addTable(rows, {
    x: 0.5, y: 1.4, w: 5.6, colW: [2.8, 1.4, 1.4], rowH: 0.62, border: { type: "solid", pt: 0.5, color: "D5E0DC" },
    fill: { color: HEX.lt1 }, valign: "middle", margin: [0, 0.12, 0, 0.12], objectName: "Results table",
  });
  s.addShape(pres.ShapeType.roundRect, { x: 6.4, y: 1.4, w: 3.1, h: 3.1, rectRadius: 0.1, fill: { color: C.background2 }, line: { color: C.background2 }, objectName: "Takeaway card" });
  s.addText([
    { text: "Why dense scores lower", options: { bold: true, color: C.text2, breakLine: true } },
    { text: "A similarity score shows a passage is on topic, not that it answers the question.", options: { color: C.text1, breakLine: true } },
    { text: " ", options: { breakLine: true, fontSize: 8 } },
    { text: "Next: measure the NOT_SUPPORTED reply with a real key.", options: { color: C.accent1, bold: true } },
  ], { x: 6.6, y: 1.55, w: 2.7, h: 2.8, fontSize: 14, margin: 0, valign: "top", isTextBox: true, objectName: "Takeaway text" });
}

// ---- 9. bugs ---------------------------------------------------------------------------------
{
  const s = content("Results", "Bugs found by running it",
    "Three real problems surfaced only by running the code. None of them would have been caught by reading it.");
  const bugs = [
    ["Unloadable binary", "sentence-transformers pulled in a scipy build that will not load on this macOS.", "Plain transformers instead"],
    ["Silent crash", "Importing faiss before torch segfaulted the process.", "Import order pinned in code"],
    ["Thread-only failure", "Grad mode is per thread, so embeddings broke under the API.", "inference_mode plus a test"],
  ];
  bugs.forEach(([head, body, fix], i) => {
    const x = 0.5 + i * 3.1;
    s.addShape(pres.ShapeType.roundRect, { x, y: 1.4, w: 2.8, h: 3.4, rectRadius: 0.12, fill: { color: C.background2 }, line: { color: C.background2 }, shadow: shadow(), objectName: `Bug card ${i + 1}` });
    s.addText(head, { x: x + 0.2, y: 1.55, w: 2.4, h: 0.5, fontSize: 18, bold: true, color: C.accent4, margin: 0, isTextBox: true, objectName: `Bug head ${i + 1}` });
    s.addText(body, { x: x + 0.2, y: 2.1, w: 2.4, h: 1.5, fontSize: 14, color: C.text1, margin: 0, valign: "top", isTextBox: true, objectName: `Bug body ${i + 1}` });
    s.addText([{ text: "Fix: ", options: { bold: true, color: C.accent1 } }, { text: fix, options: { color: C.text1 } }], { x: x + 0.2, y: 3.8, w: 2.4, h: 0.8, fontSize: 14, margin: 0, valign: "top", isTextBox: true, objectName: `Bug fix ${i + 1}` });
  });
}

// ---- 10. limits / next ------------------------------------------------------------------------
pres.addSection({ title: "Close" });
{
  const s = content("Close", "Limits and next steps",
    "Be upfront about what is unmeasured: the Claude path has only been tested with a fake client, and Docker and CI were not run here. The main research next step is the slide-image comparison that the study is really about.");
  const col = (x, head, color, items, tag) => {
    s.addShape(pres.ShapeType.roundRect, { x, y: 1.4, w: 4.4, h: 3.4, rectRadius: 0.12, fill: { color: C.background2 }, line: { color: C.background2 }, objectName: `${tag} card` });
    s.addText(head, { x: x + 0.3, y: 1.55, w: 3.8, h: 0.5, fontSize: 20, bold: true, color, margin: 0, isTextBox: true, objectName: `${tag} head` });
    s.addText(items.map((t, i) => ({ text: t, options: { bullet: true, breakLine: i < items.length - 1, paraSpaceAfter: 8 } })),
      { x: x + 0.3, y: 2.15, w: 3.8, h: 2.5, fontSize: 14, color: C.text1, margin: 0, valign: "top", isTextBox: true, objectName: `${tag} list` });
  };
  col(0.5, "Limits today", C.accent4, [
    "Gold score is 11 of 15 under the similarity gate",
    "Claude path tested only with a fake client",
    "Docker image and CI workflow not run yet",
    "Without a key the answer is the raw best passage",
  ], "Limits");
  col(5.1, "Next steps", C.accent1, [
    "Measure NOT_SUPPORTED behaviour with a real key",
    "Add a cross-encoder reranker",
    "Run the slide-image retrieval comparison",
    "Grow the reworded question set",
  ], "Next");
}

// ---- 11. closing ---------------------------------------------------------------------------------
{
  const s = pres.addSlide({ masterName: "TITLE_DARK", sectionTitle: "Close" });
  s.addText("Ask in plain words. Get a cited answer, or an honest no.", { placeholder: "title" });
  s.addText("Embeddings, FAISS and Claude, tested, documented and ready to run with make run.", { placeholder: "body" });
  s.addNotes("Close on the product promise. Offer a live demo: ask a reworded question such as what stops a recursive call from running forever, then an off-topic one.");
}

(async () => {
  await pres.writeFile({ fileName: OUT });
  console.log("wrote", OUT);
})();
