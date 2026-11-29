const TOKEN_KEY = "veritext_access_token";
const USER_KEY = "veritext_user";
const REFRESH_KEY = "veritext_refresh_token";

// Token akses hanya disimpan di memori halaman (hilang saat tab dimuat ulang atau ditutup). Sesi dipulihkan lewat
// cookie refresh HttpOnly (lihat restoreSession), sehingga token tidak pernah ada di penyimpanan yang bisa dibaca skrip.
let memoryToken: string | null = null;

export function getStoredToken(): string | null {
  localStorage.removeItem(TOKEN_KEY);
  sessionStorage.removeItem(TOKEN_KEY);
  return memoryToken;
}

export function getStoredUser<T>(): T | null {
  const raw = localStorage.getItem(USER_KEY) || sessionStorage.getItem(USER_KEY);
  if (!raw) return null;
  try {
    return JSON.parse(raw) as T;
  } catch {
    return null;
  }
}

export function saveStoredSession(token: string, user: unknown, remember = false): void {
  clearStoredSession();
  memoryToken = token;
  (remember ? localStorage : sessionStorage).setItem(USER_KEY, JSON.stringify(user));
}

export function updateStoredToken(token: string): void {
  memoryToken = token;
}

export function updateStoredUser(user: unknown): void {
  if (!memoryToken && !localStorage.getItem(USER_KEY) && !sessionStorage.getItem(USER_KEY)) return;
  const target = localStorage.getItem(USER_KEY) ? localStorage : sessionStorage;
  target.setItem(USER_KEY, JSON.stringify(user));
}

export function clearStoredSession(): void {
  memoryToken = null;
  [TOKEN_KEY, USER_KEY, REFRESH_KEY].forEach((k) => {
    localStorage.removeItem(k);
    sessionStorage.removeItem(k);
  });
}
