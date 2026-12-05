import { ref } from "vue";
import { useRoute, useRouter } from "vue-router";
import { useNotification } from "./useNotification";
import { apiClient } from "../services/api";
import { auditService } from "../services/auditService";
import type { CertificateDetails } from "../components/verify";

const UUID_RE = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;

export function useVerifyLookup() {
  const route = useRoute();
  const router = useRouter();
  const { showNotification } = useNotification();

  const isValid = ref(false);
  const isChecking = ref(false);
  const isInvoiceMode = ref(false);
  const invoiceOrderId = ref("");
  const invoiceLoading = ref(false);
  const invoiceInfo = ref<{ status?: string; package_name?: string; gross_amount?: number; customer_email?: string } | null>(null);
  const serverReason = ref("");
  const certDetails = ref<CertificateDetails>({
    uuid: "", title: "", examiner: "", auditDate: "",
    compositeScore: 0, lexicalScore: 0, semanticScore: 0, styloScore: 0,
  });

  async function handleLookup(targetUuid: string) {
    const clean = targetUuid?.trim();
    isInvoiceMode.value = false;
    serverReason.value = "";
    if (!clean) { certDetails.value.uuid = ""; isValid.value = false; return; }
    if (!UUID_RE.test(clean)) {
      isValid.value = false;
      certDetails.value.uuid = clean;
      serverReason.value = "Format kode sertifikat tidak valid (harus berupa UUID).";
      showNotification("Format kode sertifikat tidak valid.", "error");
      return;
    }
    isChecking.value = true;
    try {
      const res = await auditService.verifyCertificate(clean);
      isValid.value = Boolean(res?.is_valid);
      const rawDate = res?.audit_date ? new Date(res.audit_date) : null;
      const formattedDate = rawDate && !Number.isNaN(rawDate.getTime())
        ? rawDate.toLocaleDateString("id-ID", { day: "numeric", month: "long", year: "numeric" }) : "-";
      certDetails.value = {
        uuid: clean, title: res?.document_title || "Naskah Terverifikasi",
        examiner: res?.user_name || "Pengguna terdaftar", auditDate: formattedDate,
        compositeScore: res?.score_composite ?? 0, lexicalScore: res?.tier_scores?.lexical ?? 0,
        semanticScore: res?.tier_scores?.semantic ?? 0, styloScore: res?.tier_scores?.stylometric ?? 0,
        coverageNote: res?.coverage_note ?? null,
      };
      if (res?.is_valid) showNotification("Sertifikat berhasil divalidasi.", "success");
      else { serverReason.value = res?.message || "Kode sertifikat tidak ditemukan."; showNotification(serverReason.value, "error"); }
      if (route.params.uuid !== clean) router.replace(`/verify/${encodeURIComponent(clean)}`);
    } catch (err: any) {
      isValid.value = false; certDetails.value.uuid = clean;
      const rawDetail = err?.response?.data?.detail;
      serverReason.value = typeof rawDetail === "string" ? rawDetail : "Kode sertifikat tidak ditemukan atau tidak valid.";
      showNotification(serverReason.value, "error");
    } finally { isChecking.value = false; }
  }

  async function lookupInvoice(orderId: string) {
    invoiceInfo.value = null;
    if (!orderId) return;
    invoiceLoading.value = true;
    try {
      const res = await apiClient.get(`/verify/invoice/${encodeURIComponent(orderId)}`);
      invoiceInfo.value = res.data?.data ?? null;
    } catch { invoiceInfo.value = null; }
    finally { invoiceLoading.value = false; }
  }

  function resetVerification() {
    certDetails.value.uuid = ""; isValid.value = false; isInvoiceMode.value = false; invoiceOrderId.value = "";
    router.replace("/verify");
  }

  async function shareValidationLink() {
    const url = window.location.href;
    if (navigator.share) {
      try { await navigator.share({ title: "Sertifikat VeriText AI", url }); return; }
      catch (err) { if ((err as DOMException).name === "AbortError") return; }
    }
    try {
      await navigator.clipboard.writeText(url);
      showNotification("Tautan validasi sertifikat berhasil disalin.", "success");
    } catch { showNotification("Gagal menyalin tautan ke clipboard.", "error"); }
  }

  return {
    route, isValid, isChecking, isInvoiceMode, invoiceOrderId, invoiceLoading, invoiceInfo, serverReason, certDetails,
    handleLookup, lookupInvoice, resetVerification, shareValidationLink,
  };
}
