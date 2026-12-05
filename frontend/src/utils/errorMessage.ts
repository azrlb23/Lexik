const FIELD_LABELS: Record<string, string> = {
  email: "alamat email",
  password: "kata sandi",
  full_name: "nama lengkap",
  new_password: "kata sandi baru",
  current_password: "kata sandi saat ini",
};

const COMMON_TRANSLATIONS: Record<string, string> = {
  "email is already registered in the system": "Alamat email sudah terdaftar. Silakan masuk atau gunakan email lain.",
  "current password is incorrect": "Kata sandi saat ini tidak cocok.",
  "account is currently inactive or suspended": "Akun Anda saat ini tidak aktif atau dinonaktifkan.",
  "document not found": "Dokumen tidak ditemukan.",
  "audit report not found": "Laporan hasil pemeriksaan tidak ditemukan.",
  "invoice not found": "Faktur tidak ditemukan.",
  "forbidden: free users cannot download official pdf certificates.":
    "Pengguna Free belum dapat mengunduh sertifikat PDF resmi. Silakan upgrade ke Premium.",
  "file exceeds maximum allowed size": "Ukuran berkas melebihi batas yang diizinkan.",
  "invalid package_id": "Pilihan paket token tidak valid.",
};

const CODE_MESSAGES: Record<string, string> = {
  AUTH_001: "Email atau kata sandi yang Anda masukkan salah.",
  CHAT_001: "Permintaan ini tidak bisa diproses karena di luar batas etika penulisan.",
  CHAT_002: "Kuota coba gratis habis. Beli token atau upgrade ke Premium untuk melanjutkan.",
  AUDIT_001: "Saldo token Anda tidak mencukupi untuk melakukan tindakan ini.",
  AI_001: "Layanan parafrase AI sedang sibuk atau tidak tersedia. Silakan coba lagi.",
  DOC_004: "Naskah dokumen tidak ditemukan dalam sistem.",
  COVERAGE_001: "Sertifikat resmi hanya dapat diterbitkan setelah pemindaian web selesai.",
  BILLING_002: "Gagal memproses transaksi dengan penyedia pembayaran. Silakan coba lagi.",
  EMAIL_001: "Gagal memverifikasi kode OTP email.",
};

export function friendlyChatError(err: any): string {
  const detail: string = err?.response?.data?.detail || "";
  if (detail.includes("CHAT_001")) return CODE_MESSAGES.CHAT_001;
  if (detail.includes("CHAT_002") || detail.includes("AUDIT_001")) return CODE_MESSAGES.CHAT_002;
  return detail.replace(/^[A-Z0-9_]+:\s*/, "") || "Parafrase belum bisa diproses. Coba lagi sebentar lagi.";
}

export function cleanErrorMessage(raw: string): string {
  if (!raw || typeof raw !== "string") return "";
  const trimmed = raw.trim();
  const codeMatch = trimmed.match(/^([A-Z0-9_]+):\s*(.+)$/);
  if (codeMatch) {
    const [, code, message] = codeMatch;
    if (CODE_MESSAGES[code]) return CODE_MESSAGES[code];
    return message.trim();
  }
  const lower = trimmed.toLowerCase();
  for (const [key, translated] of Object.entries(COMMON_TRANSLATIONS)) {
    if (lower.includes(key)) return translated;
  }
  return trimmed;
}

export function readableDetail(detail: unknown, fallback: string): string {
  if (typeof detail === "string" && detail.trim()) {
    return cleanErrorMessage(detail) || fallback;
  }
  if (detail && typeof detail === "object" && !Array.isArray(detail)) {
    const obj = detail as Record<string, any>;
    if (obj.code && CODE_MESSAGES[obj.code]) return CODE_MESSAGES[obj.code];
    if (obj.message && typeof obj.message === "string") return cleanErrorMessage(obj.message) || fallback;
    if (obj.detail) return readableDetail(obj.detail, fallback);
  }
  if (Array.isArray(detail) && detail.length) {
    const fields = detail
      .map((d: any) => FIELD_LABELS[String(d?.field ?? d?.loc?.slice?.(-1)?.[0] ?? "")] || null)
      .filter((f, i, all): f is string => !!f && all.indexOf(f) === i);
    return fields.length ? `Periksa kembali ${fields.join(" dan ")} Anda.` : fallback;
  }
  return fallback;
}

export function apiErrorMessage(err: any, fallback: string): string {
  if (!err) return fallback;
  const data = err?.response?.data;
  if (data) {
    if (data.detail !== undefined) {
      const res = readableDetail(data.detail, "");
      if (res) return res;
    }
    if (data.message && typeof data.message === "string") {
      const res = cleanErrorMessage(data.message);
      if (res) return res;
    }
  }
  if (err?.message && typeof err.message === "string" && !err.message.includes("status code")) {
    return cleanErrorMessage(err.message) || fallback;
  }
  return fallback;
}
