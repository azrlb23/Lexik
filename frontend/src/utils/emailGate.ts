import type { AuthStateContext } from "./navigation.ts";

export const VERIFY_EMAIL_PATH = "/verifikasi-email";

/**
 * Pengguna yang emailnya belum terverifikasi hanya boleh membuka halaman verifikasi.
 * Mengembalikan tujuan pengalihan, atau null bila akses boleh dilanjutkan.
 * Hanya `email_verified === false` yang memblokir, sehingga sesi lama tanpa field itu tidak terkunci.
 */
export function evaluateEmailGate(
  cleanPath: string,
  needsAuth: boolean,
  authStore: AuthStateContext,
  userRole: string
): { path: string } | null {
  if (!authStore.isAuthenticated || userRole === "ADMIN") return null;
  const unverified = authStore.user?.email_verified === false;
  if (unverified && needsAuth && cleanPath !== VERIFY_EMAIL_PATH) return { path: VERIFY_EMAIL_PATH };
  if (!unverified && cleanPath === VERIFY_EMAIL_PATH) return { path: userRole === "ADMIN" ? "/admin" : "/dashboard" };
  return null;
}
