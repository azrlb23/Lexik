export interface InvoiceRow {
  orderId: string;
  name: string;
  amount: number;
  status: string;
  date: string;
  expiresAt: string | null;
}

const fmtDate = (iso?: string) =>
  iso ? new Date(iso).toLocaleDateString("id-ID", { day: "numeric", month: "short", year: "numeric" }) : "-";

export function toInvoiceRow(i: any): InvoiceRow {
  let status = i.status || "PENDING";
  if (status === "PENDING" && i.expires_at && new Date(i.expires_at).getTime() <= Date.now()) {
    status = "FAILED";
  }
  return {
    orderId: i.order_id || i.id || "-",
    name: i.package_name || "Top-up token",
    amount: Number(i.gross_amount) || 0,
    status,
    date: fmtDate(i.created_at),
    expiresAt: i.expires_at || null,
  };
}

/** Pesanan masih menunggu pembayaran dan belum melewati batas waktunya. */
export function isResumable(row: InvoiceRow): boolean {
  if (row.status !== "PENDING" || !row.orderId || row.orderId === "-") return false;
  return !row.expiresAt || new Date(row.expiresAt).getTime() > Date.now();
}

export function formatDeadline(iso: string | null): string {
  if (!iso) return "";
  return new Date(iso).toLocaleString("id-ID", { day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" });
}
