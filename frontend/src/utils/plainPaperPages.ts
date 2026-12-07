import type { HeatmapAnnotation } from "../types";
import type { PaperParagraph } from "../components/workspace/InteractivePaperView.vue";

const HEAD_RE = /^(Keywords|Abstract|Background|Objective|Methods|Results|Conclusion|Introduction|ARTICLEINFO|Contents lists|journal homepage)\b/i;

const canMerge = (prev: string, cur: string) =>
  prev.length >= 45 && !/[.!?:;]$/.test(prev) && (cur.length >= 35 || /^[a-z,;)\]]/.test(cur)) && !HEAD_RE.test(cur);

function sliceSpan(
  raw: string,
  sp: { start: number; end: number },
  sorted: HeatmapAnnotation[],
  isVisible: (a: HeatmapAnnotation) => boolean,
  out: { text: string; anno?: HeatmapAnnotation }[],
): boolean {
  let pos = sp.start;
  let hit = false;
  for (const a of sorted) {
    if (a.end <= sp.start || a.start >= sp.end) continue;
    const s = Math.max(pos, Math.max(sp.start, a.start));
    const e = Math.min(sp.end, Math.max(s, a.end));
    if (s > pos) out.push({ text: raw.slice(pos, s) });
    if (e > s) {
      out.push({ text: raw.slice(s, e), anno: a });
      if (isVisible(a)) hit = true;
    }
    pos = Math.max(pos, e);
  }
  if (pos < sp.end) out.push({ text: raw.slice(pos, sp.end) });
  return hit;
}

export function buildPlainParagraphs(
  raw: string,
  annotations: HeatmapAnnotation[],
  isVisible: (a: HeatmapAnnotation) => boolean,
): PaperParagraph[] {
  if (!raw) return [];
  const sorted = [...annotations].sort((x, y) => x.start - y.start);
  const groups: { spans: { start: number; end: number }[]; last: string; len: number }[] = [];
  let cur: { spans: { start: number; end: number }[]; last: string; len: number } | null = null;
  let cursor = 0;
  for (const line of raw.split("\n")) {
    const start = cursor;
    const end = cursor + line.length;
    const trimmed = line.trim();
    cursor = end + 1;
    if (!trimmed) { cur = null; continue; }
    if (cur && canMerge(cur.last, trimmed)) {
      cur.spans.push({ start, end });
      cur.last = trimmed;
      cur.len += 1 + line.length;
    } else {
      cur = { spans: [{ start, end }], last: trimmed, len: line.length };
      groups.push(cur);
    }
  }
  return groups.map((g) => {
    const slices: { text: string; anno?: HeatmapAnnotation }[] = [];
    let hasActive = false;
    g.spans.forEach((sp, i) => {
      if (i > 0) slices.push({ text: " " });
      if (sliceSpan(raw, sp, sorted, isVisible, slices)) hasActive = true;
    });
    return { slices, len: g.len, hasActive };
  });
}

export function groupPlainPages(paragraphs: PaperParagraph[], onlyHighlighted: boolean): PaperParagraph[][] {
  const list = onlyHighlighted ? paragraphs.filter((p) => p.hasActive) : paragraphs;
  const grouped: PaperParagraph[][] = [];
  let cur: PaperParagraph[] = [];
  let len = 0;
  for (const p of list) {
    if (cur.length && len + p.len > 1800) { grouped.push(cur); cur = []; len = 0; }
    cur.push(p);
    len += p.len;
  }
  if (cur.length) grouped.push(cur);
  return grouped;
}
