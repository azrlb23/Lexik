const STANDARD_LOCAL_PART_REGEX = /^[a-zA-Z0-9_.+-]+$/;
const GMAIL_USERNAME_REGEX = /^[a-zA-Z0-9.]+$/;

export interface EmailValidationResult {
  valid: boolean;
  message?: string;
}

export function validateStrictEmail(emailStr: string): EmailValidationResult {
  const cleaned = emailStr.trim();
  if (!cleaned || !cleaned.includes("@")) {
    return { valid: false, message: "Format alamat email tidak valid." };
  }

  const parts = cleaned.split("@");
  if (parts.length !== 2) {
    return { valid: false, message: "Format alamat email tidak valid." };
  }

  const [localPart, domainRaw] = parts;
  const domain = domainRaw.toLowerCase();

  if (!localPart || !domain || !domain.includes(".")) {
    return { valid: false, message: "Format alamat email tidak valid (contoh: nama@email.com)." };
  }

  if (!STANDARD_LOCAL_PART_REGEX.test(localPart)) {
    return { valid: false, message: "Karakter khusus pada nama pengguna email tidak diizinkan." };
  }

  if (domain === "gmail.com" || domain === "googlemail.com") {
    if (!GMAIL_USERNAME_REGEX.test(localPart)) {
      return {
        valid: false,
        message: "Alamat Gmail hanya boleh memuat huruf (a-z), angka (0-9), dan titik (.). Simbol khusus tidak diizinkan oleh Google.",
      };
    }
    const pureLen = localPart.replace(/\./g, "").length;
    if (pureLen < 6 || pureLen > 30) {
      return {
        valid: false,
        message: "Nama pengguna Gmail harus terdiri dari 6 hingga 30 karakter.",
      };
    }
    if (localPart.startsWith(".") || localPart.endsWith(".") || localPart.includes("..")) {
      return {
        valid: false,
        message: "Titik pada alamat Gmail tidak boleh di awal, di akhir, atau berturut-turut.",
      };
    }
  }

  return { valid: true };
}
