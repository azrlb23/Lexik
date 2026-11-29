export function safeHttpUrl(raw?: string | null): string | null {
  const s = (raw || "").trim();
  if (!s) return null;
  try {
    const parsed = new URL(s);
    return parsed.protocol === "http:" || parsed.protocol === "https:" ? parsed.toString() : null;
  } catch {
    return null;
  }
}
