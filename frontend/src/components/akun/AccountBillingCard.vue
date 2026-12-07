<script setup lang="ts">
import { computed, onMounted, ref } from "vue";
import { useAuthStore } from "../../stores/auth";
import { billingService } from "../../services/billingService";
import type { InvoiceRow } from "../../composables/useTokenPurchase";
import InvoiceList from "../token/InvoiceList.vue";

const authStore = useAuthStore();
const invoices = ref<InvoiceRow[]>([]);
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
  <section class="rounded-xl border border-black/[0.06] bg-white p-6 shadow-[0_2px_12px_-4px_rgba(16,24,32,0.06)]">
    <div class="flex items-start justify-between gap-3">
      <div>
        <h2 class="text-[17px] font-semibold tracking-[-0.02em] text-[#101820]">Paket &amp; Riwayat Pembelian</h2>
        <p class="mt-0.5 text-[13px] text-[#354B60]">{{ isPremium ? "Premium Aktif Permanen" : "Paket Gratis" }}</p>
      </div>
      <router-link
        to="/billing"
        class="vt-btn-dark inline-flex h-8 shrink-0 items-center rounded-lg px-3.5 text-[12.5px] font-semibold"
      >Isi Token</router-link>
    </div>

    <div class="mt-5 grid grid-cols-2 gap-4 border-y border-dotted border-black/[0.12] py-4">
      <div>
        <p class="text-[12px] text-[#354B60]">Saldo token</p>
        <p class="mt-0.5 text-[18px] font-semibold tabular-nums text-[#101820]">{{ authStore.tokenBalance }} token</p>
      </div>
      <div>
        <p class="text-[12px] text-[#354B60]">Kuota AI</p>
        <p class="mt-0.5 text-[14.5px] font-semibold text-[#101820]">{{ aiQuotaLabel }}</p>
      </div>
    </div>

    <div class="mt-4">
      <p class="text-[12.5px] font-semibold text-[#354B60]">Riwayat pembelian</p>
      <InvoiceList :invoices="invoices" />
    </div>
  </section>
</template>
