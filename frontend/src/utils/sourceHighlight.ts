export interface TextSegment {
  text: string;
  matchIdx: number | null;
}

export function buildSourceTextSegments(
  txt: string,
  highlights: Array<{ matched_source_text?: string | null }>
): TextSegment[] {
  if (!txt) return [];
  const needles = highlights
    .map((m, idx) => ({ idx, needle: (m.matched_source_text || "").trim() }))
    .filter((x) => x.needle.length >= 16);
  if (!needles.length) return [{ text: txt, matchIdx: null }];

  const lower = txt.toLowerCase();
  const spans: { start: number; end: number; idx: number }[] = [];
  for (const { idx, needle } of needles) {
    const pos = lower.indexOf(needle.slice(0, 80).toLowerCase());
    if (pos >= 0) spans.push({ start: pos, end: Math.min(txt.length, pos + needle.length), idx });
  }
  spans.sort((a, b) => a.start - b.start);
  const out: TextSegment[] = [];
  let cur = 0;
  for (const sp of spans) {
    if (sp.start < cur) continue;
    if (sp.start > cur) out.push({ text: txt.slice(cur, sp.start), matchIdx: null });
    out.push({ text: txt.slice(sp.start, sp.end), matchIdx: sp.idx });
    cur = sp.end;
  }
  if (cur < txt.length) out.push({ text: txt.slice(cur), matchIdx: null });
  return out;
}
