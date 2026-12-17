// Default is in person: coming back to an earlier slide is a return.
// Online days use the recording: a jump backward of REWIND_SECONDS is a rewind.
// Either way, two looks back at the same slide means stuck. One does not.

export const STUCK_RETURNS = 2;
export const REWIND_SECONDS = 3;

export function indexOf(deck, id) {
  return deck.slides.findIndex((slide) => slide.id === id);
}

export function slideById(deck, id) {
  return deck.slides.find((slide) => slide.id === id) || null;
}

export function summarize(deck, events) {
  const returns = [];
  const skips = [];
  let stays = 0;

  for (const event of events) {
    if (event.type === "stay") {
      stays += 1;
      continue;
    }
    if (event.type !== "go") continue;
    const from = indexOf(deck, event.from);
    const to = indexOf(deck, event.to);
    if (from < 0 || to < 0) continue;
    if (to < from) {
      returns.push({ slideId: event.to, from: event.from, to: event.to });
    } else if (to > from + 1) {
      skips.push({ from: event.from, to: event.to });
    }
  }

  const counts = {};
  for (const item of returns) {
    counts[item.slideId] = (counts[item.slideId] || 0) + 1;
  }

  const stuck = deck.slides
    .filter((slide) => (counts[slide.id] || 0) >= STUCK_RETURNS)
    .map((slide) => {
      const earlier = slideById(deck, slide.earlier);
      return {
        slideId: slide.id,
        title: slide.title,
        returns: counts[slide.id],
        earlierId: earlier ? earlier.id : null,
        earlierTitle: earlier ? earlier.title : null,
        earlierIndex: earlier ? indexOf(deck, earlier.id) : null,
      };
    });

  return {
    stays,
    skips: skips.length,
    returns: returns.length,
    counts,
    stuck,
  };
}

// Short lines such as "OK" are left in the full list and skipped in the excerpt.
export function spokenExcerpt(lines, maxChars = 320) {
  const clean = (lines || []).map((line) => line.trim()).filter(Boolean);
  const picked = [];
  let used = 0;
  for (const text of clean) {
    if (text.length < 20) continue;
    if (picked.length && used + text.length > maxChars) break;
    picked.push(text);
    used += text.length + 1;
    if (picked.length === 2) break;
  }
  return { text: picked.join(" "), shown: picked.length, total: clean.length };
}

export function slideAtTime(deck, time) {
  return (
    deck.slides.find(
      (slide) => slide.start != null && slide.end != null && time >= slide.start && time < slide.end,
    ) || null
  );
}

export function summarizeRecording(deck, events) {
  const rewinds = [];
  const skips = [];
  let pauses = 0;

  for (const event of events) {
    if (event.type === "pause") {
      pauses += 1;
      continue;
    }
    if (event.type !== "seek") continue;
    if (event.from - event.to >= REWIND_SECONDS) {
      const slide = slideAtTime(deck, event.to);
      if (slide) rewinds.push({ slideId: slide.id, from: event.from, to: event.to });
    } else if (event.to - event.from >= REWIND_SECONDS) {
      skips.push({ from: event.from, to: event.to });
    }
  }

  const counts = {};
  for (const item of rewinds) {
    counts[item.slideId] = (counts[item.slideId] || 0) + 1;
  }

  const stuck = deck.slides
    .filter((slide) => (counts[slide.id] || 0) >= STUCK_RETURNS)
    .map((slide) => {
      const earlier = slideById(deck, slide.earlier);
      return {
        slideId: slide.id,
        title: slide.title,
        rewinds: counts[slide.id],
        earlierId: earlier ? earlier.id : null,
        earlierTitle: earlier ? earlier.title : null,
        earlierIndex: earlier ? indexOf(deck, earlier.id) : null,
        earlierStart: earlier ? earlier.start : null,
      };
    });

  return {
    pauses,
    skips: skips.length,
    rewinds: rewinds.length,
    counts,
    stuck,
  };
}
