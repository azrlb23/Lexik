<script setup lang="ts">
import { computed, ref, toRef } from "vue";
import { rupiah, type InvoiceRow } from "../../composables/useTokenPurchase";
import { useModalA11y } from "../../composables/useModalA11y";
import { useResumePayment } from "../../composables/useResumePayment";
import { formatDeadline, isResumable } from "../../utils/invoiceRow";

const props = defineProps<{ open: boolean; invoices: InvoiceRow[] }>();
const emit = defineEmits<{ (e: "close"): void; (e: "changed"): void }>();

const modalRef = ref<HTMLElement | null>(null);
useModalA11y(toRef(props, "open"), modalRef, () => emit("close"));
const { resumingId, resume } = useResumePayment(() => emit("changed"));
const pending = computed(() => props.invoices.filter(isResumable));
</script>

<template>
  <Teleport to="body">
    <Transition name="vt-mac-modal">
      <div v-if="open" class="fixed inset-0 z-[70] flex items-end justify-center bg-[#101820]/20 p-4 backdrop-blur-[2px] sm:items-center" @click.self="emit('close')">
        <div ref="modalRef" tabindex="-1" class="vt-mac-dialog max-h-[82vh] w-full max-w-lg overflow-y-auto rounded-lg border border-black/[0.06] bg-white p-5 shadow-float" role="dialog" aria-modal="true" aria-labelledby="menunggu-judul">
          <div class="flex items-start justify-between gap-3 border-b border-black/[0.06] pb-3">
            <div>
              <h3 id="menunggu-judul" class="text-[16px] font-semibold tracking-[-0.02em] text-[#101820]">Pembayaran menunggu</h3>
              <p class="mt-0.5 text-[12.5px] text-[#354B60]">Lanjutkan pesanan yang belum selesai dibayar tanpa membuat pesanan baru.</p>
            </div>
            <button type="button" aria-label="Tutup" class="flex h-8 w-8 shrink-0 cursor-pointer items-center justify-center rounded-full text-[#354B60] transition-colors hover:bg-black/[0.04] hover:text-[#101820]" @click="emit('close')">
              <svg class="h-4 w-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" aria-hidden="true"><path stroke-linecap="round" stroke-linejoin="round" d="M6 18L18 6M6 6l12 12" /></svg>
            </button>
          </div>
          <p v-if="pending.length === 0" class="py-8 text-center text-[13.5px] text-[#354B60]">Tidak ada pembayaran yang menunggu.</p>
          <ul v-else class="divide-y divide-black/[0.05]">
            <li v-for="i in pending" :key="i.orderId" class="flex items-center justify-between gap-4 py-4">
              <div class="min-w-0">
                <p class="truncate text-[14px] font-semibold text-[#101820]">{{ i.name }}</p>
                <p class="truncate text-[12.5px] text-[#354B60]">{{ i.orderId }}</p>
                <p v-if="i.expiresAt" class="text-[12px] text-[#354B60]">Berlaku sampai {{ formatDeadline(i.expiresAt) }}</p>
              </div>
              <div class="flex shrink-0 flex-col items-end gap-2">
                <p class="text-[14px] font-semibold tabular-nums text-[#101820]">{{ rupiah(i.amount) }}</p>
                <button type="button" :disabled="resumingId !== null" class="vt-btn-dark inline-flex h-9 cursor-pointer items-center justify-center rounded-lg px-3.5 text-[13px] font-semibold focus:outline-none focus-visible:ring-2 focus-visible:ring-[#354B60] focus-visible:ring-offset-2 disabled:cursor-not-allowed disabled:opacity-40" @click="resume(i.orderId)">
                  {{ resumingId === i.orderId ? "Membuka..." : "Lanjutkan bayar" }}
                </button>
              </div>
            </li>
          </ul>
        </div>
      </div>
    </Transition>
  </Teleport>
</template>
