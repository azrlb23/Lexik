import type { HeatmapAnnotation, MatchedSource } from "../types";

export interface AuditVerdict {
  text: "Aman" | "Perlu ditinjau" | "Perlu direvisi";
  tone: string;
  triggerNote?: string;
}

export function evaluateAuditVerdict(
  composite: number,
  sources: MatchedSource[] = [],
  annotations: HeatmapAnnotation[] = [],
): AuditVerdict {
  const maxSrc = sources.reduce((m, s) => Math.max(m, Number(s.contribution_pct || 0)), 0);
  const counts = new Map<string, number>();
  for (const a of annotations) {
    if (a.tier !== "T1" || a.color === "RESOLVED_GREEN") continue;
    const sim = Number(a.similarity || 0);
    const simNorm = sim > 1 ? sim / 100 : sim;
    if (simNorm >= 0.95) {
      const key = a.source_title || "__unknown__";
      counts.set(key, (counts.get(key) || 0) + 1);
    }
  }
  const maxVerbatim = Math.max(0, ...counts.values());

  if (composite > 40 || maxSrc >= 20) {
    const triggerNote = composite <= 40 ? `Terdeteksi satu sumber dominan sebesar ${maxSrc.toFixed(1)}%` : undefined;
    return { text: "Perlu direvisi", tone: "text-[#B91C1C]", triggerNote };
  }
  if (composite > 20 || maxSrc >= 5 || maxVerbatim >= 5) {
    const triggerNote =
      composite <= 20
        ? maxSrc >= 5
          ? `Terdeteksi sumber tunggal dominan ${maxSrc.toFixed(1)}%`
          : `Terdeteksi ${maxVerbatim} kalimat verbatim identik dari satu sumber`
        : undefined;
    return { text: "Perlu ditinjau", tone: "text-[#B45309]", triggerNote };
  }
  return { text: "Aman", tone: "text-[#047857]" };
}
