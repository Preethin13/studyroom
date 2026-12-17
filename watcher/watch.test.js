import assert from "node:assert/strict";
import { deck, sampleOnline, sampleSession } from "./materials.js";
import { slideAtTime, spokenExcerpt, summarize, summarizeRecording } from "./watch.js";

const report = summarize(deck, sampleSession);

assert.equal(report.stays, 1);
assert.equal(report.skips, 1);
assert.equal(report.returns, 3);
assert.equal(report.counts.s7, 2);
assert.equal(report.counts.s6, 1);
assert.equal(report.stuck.length, 1);
assert.equal(report.stuck[0].slideId, "s7");
assert.equal(report.stuck[0].title, "Return to closure properties");
assert.equal(report.stuck[0].returns, 2);
assert.equal(report.stuck[0].earlierTitle, "Last time");
assert.equal(report.stuck[0].earlierIndex, 0);

const oneReturn = summarize(deck, [{ type: "go", from: "s8", to: "s7" }]);
assert.equal(oneReturn.stuck.length, 0);
assert.equal(oneReturn.returns, 1);

const onlyStay = summarize(deck, [{ type: "stay", slide: "s1" }]);
assert.equal(onlyStay.stuck.length, 0);
assert.equal(onlyStay.stays, 1);

const onlySkip = summarize(deck, [{ type: "go", from: "s1", to: "s4" }]);
assert.equal(onlySkip.stuck.length, 0);
assert.equal(onlySkip.skips, 1);

const normalNext = summarize(deck, [{ type: "go", from: "s3", to: "s4" }]);
assert.equal(normalNext.skips, 0);
assert.equal(normalNext.returns, 0);

const online = summarizeRecording(deck, sampleOnline);
assert.equal(online.pauses, 1);
assert.equal(online.skips, 1);
assert.equal(online.rewinds, 3);
assert.equal(online.counts.s7, 2);
assert.equal(online.counts.s8, 1);
assert.equal(online.stuck.length, 1);
assert.equal(online.stuck[0].slideId, "s7");
assert.equal(online.stuck[0].earlierTitle, "Last time");
assert.equal(online.stuck[0].earlierStart, deck.slides[0].start);

const oneRewind = summarizeRecording(deck, [{ type: "seek", from: 1600, to: 1400 }]);
assert.equal(slideAtTime(deck, 1400).id, "s5");
assert.equal(oneRewind.stuck.length, 0);
assert.equal(oneRewind.rewinds, 1);

const gap = slideAtTime(deck, 0);
assert.equal(gap, null);
assert.equal(deck.slides.filter((slide) => slide.start == null).map((slide) => slide.id).join(","), "s2,s12");

const lastTime = spokenExcerpt(deck.slides[0].lines);
assert.equal(deck.slides[0].lines[0].startsWith("So we'll show that"), true);
assert.equal(lastTime.total, 6);
assert.equal(lastTime.text.includes("union"), true);

const quiet = spokenExcerpt(deck.slides[1].lines);
assert.equal(quiet.total, 0);
assert.equal(quiet.text, "");

const closure = spokenExcerpt(deck.slides[6].lines);
assert.equal(closure.text.includes("OK, almost ready"), false);
assert.equal(closure.text.includes("closure properties"), true);

console.log(JSON.stringify({ inPerson: report, online }, null, 2));
console.log("materials tests passed");
