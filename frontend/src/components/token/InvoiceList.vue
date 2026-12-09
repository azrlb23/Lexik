<script setup lang="ts">
import { ref } from "vue";
import { rupiah, type InvoiceRow } from "../../composables/useTokenPurchase";
import { useNotification } from "../../composables/useNotification";
import { billingService } from "../../services/billingService";
import { useResumePayment } from "../../composables/useResumePayment";
import { isResumable } from "../../utils/invoiceRow";
import { apiErrorMessage } from "../../utils/errorMessage";
import CancelInvoiceModal from "./CancelInvoiceModal.vue";

defineProps<{ invoices: InvoiceRow[] }>();
const emit = defineEmits<{ (e: "changed"): void }>();
const { resumingId, resume } = useResumePayment(() => emit("changed"));
const { showNotification } = useNotification();
const downloading = ref<string | null>(null);
const cancelTarget = ref<string | null>(null);
const cancelling = ref(false);
const label = (s: string) => ({ PAID: "Lunas", PENDING: "Menunggu pembayaran", EXPIRED: "Kedaluwarsa", FAILED: "Gagal", CANCEL: "Dibatalkan" } as Record<string, string>)[s] || s;
const tone = (s: string) => (s === "PAID" ? "text-[#047857]" : s === "PENDING" ? "text-[#354B60]" : "text-[#B91C1C]");

async function downloadReceipt(orderId: string) {
  if (!orderId || orderId === "-") return;
  downloading.value = orderId;
  try {
    await billingService.downloadInvoicePdf(orderId);
  } catch {
    showNotification("Kuitansi PDF belum bisa diunduh.", "error");
  } finally {
    downloading.value = null;
  }
}

async function onConfirmCancel(reason: string) {
  if (!cancelTarget.value || cancelling.value) return;
  cancelling.value = true;
  try {
    await billingService.cancelInvoice(cancelTarget.value, reason);
    showNotification("Transaksi berhasil dibatalkan.", "info");
    cancelTarget.value = null;
    emit("changed");
  } catch (err) {
    showNotification(apiErrorMessage(err, "Gagal membatalkan transaksi."), "error");
  } finally {
    cancelling.value = false;
  }
}
</script>

<template>
  <section aria-label="Riwayat pembelian">
    <p v-if="invoices.length === 0" class="py-8 text-center text-[13.5px] text-[#354B60]">Belum ada pembelian token.</p>
    <ul v-else class="mt-2 divide-y divide-black/[0.05]">
      <li v-for="i in invoices" :key="i.orderId" class="flex items-center justify-between gap-4 py-3.5">
        <div class="min-w-0">
          <p class="truncate text-[14px] font-semibold text-[#101820]">{{ i.name }}</p>
          <p class="truncate text-[12.5px] text-[#354B60]">{{ i.date }} ({{ i.orderId }})</p>
        </div>
        <div class="flex shrink-0 items-center gap-4">
          <div class="text-right">
            <p class="text-[14px] font-semibold tabular-nums text-[#101820]">{{ rupiah(i.amount) }}</p>
            <p class="text-[12px] font-medium" :class="tone(i.status)">{{ label(i.status) }}</p>
            <div v-if="isResumable(i)" class="mt-1 flex items-center justify-end gap-3">
              <button
                type="button"
                :disabled="cancelling || resumingId !== null"
                class="cursor-pointer text-[12px] font-semibold text-[#101820] underline underline-offset-2 transition-colors hover:text-[#354B60] focus:outline-none focus-visible:ring-2 focus-visible:ring-[#354B60] disabled:cursor-not-allowed disabled:opacity-50"
                @click="resume(i.orderId)"
              >{{ resumingId === i.orderId ? "Membuka..." : "Lanjutkan pembayaran" }}</button>
              <button
                type="button"
                :disabled="cancelling || resumingId !== null"
                class="cursor-pointer text-[12px] font-semibold text-[#B91C1C] underline underline-offset-2 transition-colors hover:text-[#991B1B] focus:outline-none focus-visible:ring-2 focus-visible:ring-[#B91C1C] disabled:cursor-not-allowed disabled:opacity-50"
                @click="cancelTarget = i.orderId"
              >Batalkan</button>
            </div>
          </div>
          <button
            type="button"
            :disabled="downloading === i.orderId"
            aria-label="Unduh kuitansi"
            title="Unduh kuitansi"
            class="flex h-9 w-9 cursor-pointer items-center justify-center rounded-full text-[#354B60] transition-colors hover:bg-black/[0.04] hover:text-[#101820] focus:outline-none focus-visible:ring-2 focus-visible:ring-[#354B60] disabled:cursor-not-allowed disabled:opacity-50"
            @click="downloadReceipt(i.orderId)"
          >
            <svg v-if="downloading === i.orderId" class="h-4 w-4 animate-spin text-[#101820]" viewBox="0 0 24 24" fill="none" aria-hidden="true">
              <circle class="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" stroke-width="2" />
              <path class="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8v4a4 4 0 00-4 4H4z" />
            </svg>
            <svg v-else class="h-4 w-4 text-[#101820]" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" aria-hidden="true">
              <path stroke-linecap="round" stroke-linejoin="round" d="M12 4v11m0 0l-4-4m4 4l4-4M4 18h16" />
            </svg>
          </button>
        </div>
      </li>
    </ul>
    <CancelInvoiceModal
      :open="cancelTarget !== null"
      :order-id="cancelTarget"
      :submitting="cancelling"
      @close="cancelTarget = null"
      @confirm="onConfirmCancel"
    />
  </section>
</template>
