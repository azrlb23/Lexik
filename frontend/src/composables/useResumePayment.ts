import { ref } from "vue";
import { billingService } from "../services/billingService";
import { useAuthStore } from "../stores/auth";
import { openSnap } from "../utils/midtransSnap";
import { apiErrorMessage } from "../utils/errorMessage";
import { useNotification } from "./useNotification";
import { usePolling } from "./usePolling";

/** Membuka kembali jendela pembayaran Midtrans untuk pesanan yang masih menunggu. */
export function useResumePayment(onChanged: () => Promise<void> | void) {
  const authStore = useAuthStore();
  const { showNotification } = useNotification();
  const resumingId = ref<string | null>(null);
  let baseline = 0;
  let deadline = 0;

  const { start: startPoll } = usePolling(async () => {
    await authStore.fetchProfile();
    const credited = (authStore.user?.token_balance ?? 0) > baseline;
    if (credited) showNotification("Saldo token berhasil ditambahkan.", "success");
    if (credited || Date.now() >= deadline) {
      await onChanged();
      return true;
    }
    return false;
  }, { intervalMs: 3000, immediate: false });

  async function resume(orderId: string) {
    if (resumingId.value) return;
    resumingId.value = orderId;
    baseline = authStore.user?.token_balance ?? 0;
    try {
      const res = await billingService.resumeInvoice(orderId);
      if (!res.payment_ready || !res.client_key) {
        showNotification("Pembayaran online belum diaktifkan untuk pesanan ini.", "info");
        return;
      }
      const result = await openSnap(res.snap_token, res.client_key, Boolean(res.is_production));
      if (result === "paid" || result === "pending") {
        showNotification(result === "paid" ? "Pembayaran berhasil. Menunggu konfirmasi..." : "Menunggu pembayaran Anda diselesaikan.", result === "paid" ? "success" : "info");
        deadline = Date.now() + 60_000;
        startPoll();
      }
      await onChanged();
    } catch (err: any) {
      showNotification(apiErrorMessage(err, "Pembayaran belum bisa dilanjutkan."), "error");
      await onChanged();
    } finally {
      resumingId.value = null;
    }
  }

  return { resumingId, resume };
}
