<script setup lang="ts">
import { computed, ref } from "vue";
import { useAuthStore } from "../stores/auth";
import { PACKAGES, useTokenPurchase, type PurchaseTarget } from "../composables/useTokenPurchase";
import PackageCards from "../components/token/PackageCards.vue";
import UnitPurchase from "../components/token/UnitPurchase.vue";
import TokenInvoicePreview from "../components/token/TokenInvoicePreview.vue";
import TokenGuide from "../components/token/TokenGuide.vue";
import PendingPaymentsModal from "../components/token/PendingPaymentsModal.vue";
import { isResumable } from "../utils/invoiceRow";

const authStore = useAuthStore();
const p = useTokenPurchase();
const selected = ref<PurchaseTarget>(PACKAGES[1]);
const showGuide = ref(false);
const showPending = ref(false);
const pendingCount = computed(() => p.invoices.value.filter(isResumable).length);

function onChoose(next: PurchaseTarget) {
  selected.value = next;
}

async function onPay() {
  p.target.value = selected.value;
  await p.confirm();
}
</script>

<template>
  <main class="mx-auto max-w-[1360px] px-4 pb-24 pt-5 font-['Helvetica_Neue',Helvetica,Inter,system-ui,sans-serif] text-[#101820] sm:px-6 sm:pt-7">
    <header class="flex flex-wrap items-center justify-between gap-3 border-b border-black/[0.06] pb-4">
      <h1 class="text-[20px] font-semibold tracking-[-0.02em] text-[#101820]">Token &amp; Paket</h1>
      <div class="inline-flex items-center gap-3 rounded-lg border border-black/[0.08] bg-white px-3 py-1.5 text-[12.5px] font-medium text-[#101820]">
        <span>Saldo: <strong class="font-semibold tabular-nums">{{ authStore.tokenBalance }} token</strong></span>
        <span class="h-3 w-px bg-black/[0.1]" aria-hidden="true"></span>
        <span class="text-[#354B60]">{{ authStore.role === "PREMIUM" ? "Paket Premium" : "Paket Gratis" }}</span>
      </div>
    </header>

    <div v-if="pendingCount > 0" class="mt-4 flex flex-wrap items-center justify-between gap-3 rounded-lg border border-black/[0.08] bg-white px-4 py-3 text-[13.5px]" role="status">
      <p class="text-[#101820]">Ada <strong class="font-semibold tabular-nums">{{ pendingCount }}</strong> pembayaran yang belum selesai.</p>
      <button type="button" class="cursor-pointer text-[13px] font-semibold text-[#101820] underline underline-offset-2 transition-colors hover:text-[#354B60] focus:outline-none focus-visible:ring-2 focus-visible:ring-[#354B60]" @click="showPending = true">Lihat dan lanjutkan</button>
    </div>

    <div class="mt-6 grid grid-cols-1 gap-8 lg:grid-cols-12 lg:items-start">
      <div class="space-y-6 lg:col-span-7">
        <PackageCards :selected-id="selected.id" @choose="onChoose" />
        <UnitPurchase :active="selected.id === 'pkg_tokens'" @choose="onChoose" />
      </div>

      <div class="lg:col-span-5">
        <TokenInvoicePreview
          :target="selected"
          :user-name="authStore.user?.full_name || ''"
          :user-email="authStore.user?.email || ''"
          :processing="p.processing.value"
          :waiting-confirmation="p.waitingConfirmation.value"
          @pay="onPay"
        />
      </div>
    </div>

    <div class="mt-10">
      <button
        type="button"
        class="inline-flex cursor-pointer items-center gap-2 text-[13px] font-medium text-[#354B60] transition-colors hover:text-[#101820] focus:outline-none"
        :aria-expanded="showGuide"
        @click="showGuide = !showGuide"
      >
        <span>Cara kerja &amp; keuntungan token</span>
        <svg
          class="h-4 w-4 transition-transform duration-300 ease-out"
          :class="showGuide ? 'rotate-180' : ''"
          viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" aria-hidden="true"
        >
          <path stroke-linecap="round" stroke-linejoin="round" d="M19 9l-7 7-7-7" />
        </svg>
      </button>

      <div
        class="grid transition-[grid-template-rows,opacity] duration-300 ease-out"
        :class="showGuide ? 'mt-5 grid-rows-[1fr] opacity-100' : 'grid-rows-[0fr] opacity-0'"
      >
        <div class="overflow-hidden">
          <TokenGuide />
        </div>
      </div>
    </div>
    <PendingPaymentsModal :open="showPending" :invoices="p.invoices.value" @close="showPending = false" @changed="p.reload()" />
  </main>
</template>
