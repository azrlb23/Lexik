const HEAD_RE = /^(Keywords|Abstract|Background|Objective|Methods|Results|Conclusion|Introduction|ARTICLEINFO|Contents lists|journal homepage)\b/i;
const URL_EMAIL_RE = /(?:https?:\/\/|www\.|\S+@\S+\.\S+)/i;

function canMerge(prev: string, cur: string): boolean {
  return (
    prev.length >= 45 &&
    !/[.!?:;]$/.test(prev) &&
    (cur.length >= 35 || /^[a-z,;)\]]/.test(cur)) &&
    !HEAD_RE.test(cur)
  );
}

export function escapeHtml(str: string): string {
  return str
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

export function plainTextToHtml(text?: string | null): string {
  const raw = (text || "").trim();
  if (!raw) return "<p></p>";
  const groups: string[][] = [];
  let cur: string[] | null = null;
  for (const line of raw.split("\n")) {
    const t = line.trim();
    if (!t) {
      cur = null;
      continue;
    }
    if (cur && canMerge(cur[cur.length - 1], t)) {
      cur.push(t);
    } else {
      cur = [t];
      groups.push(cur);
    }
  }
  if (!groups.length) return "<p></p>";
  return groups
    .map((lines) => {
      const joined = lines.join(" ");
      const safe = escapeHtml(joined);
      const isHeading = joined.length <= 85 && !/[.!?;:,]$/.test(joined) && !URL_EMAIL_RE.test(joined);
      return isHeading ? `<h3>${safe}</h3>` : `<p>${safe}</p>`;
    })
    .join("");
}
