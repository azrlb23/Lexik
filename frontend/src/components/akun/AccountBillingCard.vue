<script setup lang="ts">
import { computed, onMounted, ref } from "vue";
import { useAuthStore } from "../../stores/auth";
import { billingService } from "../../services/billingService";
import { useModalA11y } from "../../composables/useModalA11y";
import type { InvoiceRow } from "../../composables/useTokenPurchase";
import InvoiceList from "../token/InvoiceList.vue";

const authStore = useAuthStore();
const invoices = ref<InvoiceRow[]>([]);
const openHistory = ref(false);
const modalRef = ref<HTMLElement | null>(null);
useModalA11y(openHistory, modalRef, () => { openHistory.value = false; });

const isPremium = computed(() => authStore.role === "PREMIUM");
const aiQuotaLabel = computed(() =>
  authStore.role === "FREE"
    ? `${authStore.user?.ai_trial_remaining ?? 0} / 3 sesi trial`
    : `${authStore.user?.ai_chat_allowance_remaining ?? 0} interaksi AI`,
);

onMounted(async () => {
  try {
    const data = await billingService.listInvoices();
    invoices.value = (Array.isArray(data) ? data : []).map((i: any) => ({
      orderId: i.order_id || i.id || "-",
      name: i.package_name || "Top-up token",
      amount: Number(i.gross_amount) || 0,
      status: i.status || "PENDING",
      date: i.created_at
        ? new Date(i.created_at).toLocaleDateString("id-ID", { day: "numeric", month: "short", year: "numeric" })
        : "-",
    }));
  } catch {
    invoices.value = [];
  }
});
</script>

<template>
  <section aria-labelledby="akun-paket-judul">
    <div class="flex items-start justify-between gap-3">
      <div>
        <h2 id="akun-paket-judul" class="text-[16px] font-semibold tracking-[-0.02em] text-[#101820]">Paket &amp; Token</h2>
        <p class="mt-0.5 text-[12.5px] text-[#354B60]">{{ isPremium ? "Premium Aktif Permanen" : "Paket Gratis" }}</p>
      </div>
      <div class="flex items-center gap-2">
        <button
          type="button"
          aria-label="Riwayat pembelian"
          title="Riwayat pembelian"
          class="flex h-9 w-9 shrink-0 cursor-pointer items-center justify-center rounded-full text-[#354B60] transition-colors hover:bg-black/[0.04] hover:text-[#101820]"
          @click="openHistory = true"
        >
          <svg class="h-4 w-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" aria-hidden="true">
            <path stroke-linecap="round" stroke-linejoin="round" d="M3 12a9 9 0 1 0 3-6.7L3 8" />
            <path stroke-linecap="round" stroke-linejoin="round" d="M3 3v5h5" />
            <path stroke-linecap="round" stroke-linejoin="round" d="M12 7v5l3 2" />
          </svg>
        </button>
        <router-link
          to="/billing"
          aria-label="Isi Token"
          title="Isi Token"
          class="vt-btn-dark flex h-9 w-9 shrink-0 items-center justify-center rounded-full"
        >
          <svg class="h-4 w-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true">
            <path stroke-linecap="round" stroke-linejoin="round" d="M12 5v14M5 12h14" />
          </svg>
        </router-link>
      </div>
    </div>

    <div class="mt-4 grid grid-cols-2 gap-4 border-y border-dotted border-black/[0.12] py-4">
      <div>
        <p class="text-[12px] text-[#354B60]">Saldo token</p>
        <p class="mt-0.5 text-[18px] font-semibold tabular-nums text-[#101820]">{{ authStore.tokenBalance }} token</p>
      </div>
      <div>
        <p class="text-[12px] text-[#354B60]">Kuota AI</p>
        <p class="mt-0.5 text-[14.5px] font-semibold text-[#101820]">{{ aiQuotaLabel }}</p>
      </div>
    </div>

    <Teleport to="body">
      <div v-if="openHistory" class="fixed inset-0 z-[60] flex items-end justify-center bg-[#101820]/20 p-4 backdrop-blur-[2px] sm:items-center" @click.self="openHistory = false">
        <div ref="modalRef" tabindex="-1" class="max-h-[82vh] w-full max-w-lg overflow-y-auto rounded-2xl bg-white p-6 shadow-float" role="dialog" aria-modal="true" aria-labelledby="riwayat-modal-judul">
          <div class="mb-3 flex items-center justify-between gap-3 border-b border-black/[0.06] pb-3">
            <h3 id="riwayat-modal-judul" class="text-[16px] font-semibold tracking-[-0.02em] text-[#101820]">Riwayat pembelian</h3>
            <button
              type="button"
              aria-label="Tutup"
              class="flex h-8 w-8 cursor-pointer items-center justify-center rounded-full text-[#354B60] transition-colors hover:bg-black/[0.04] hover:text-[#101820]"
              @click="openHistory = false"
            >
              <svg class="h-4 w-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" aria-hidden="true">
                <path stroke-linecap="round" stroke-linejoin="round" d="M6 18L18 6M6 6l12 12" />
              </svg>
            </button>
          </div>
          <InvoiceList :invoices="invoices" />
        </div>
      </div>
    </Teleport>
  </section>
</template>
