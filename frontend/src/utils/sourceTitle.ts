export function cleanSourceTitle(raw?: string | null): string {
  const base = (raw || "Sumber Pembanding").split(/\.\.\.(?=[A-Z0-9])/)[0].trim();
  return base.length > 110 ? `${base.slice(0, 107).trimEnd()}...` : base;
}
