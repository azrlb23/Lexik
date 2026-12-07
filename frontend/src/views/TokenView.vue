<script setup lang="ts">
import { ref } from "vue";
import { useAuthStore } from "../stores/auth";
import { PACKAGES, useTokenPurchase, type PurchaseTarget } from "../composables/useTokenPurchase";
import PackageCards from "../components/token/PackageCards.vue";
import UnitPurchase from "../components/token/UnitPurchase.vue";
import TokenInvoicePreview from "../components/token/TokenInvoicePreview.vue";
import InvoiceList from "../components/token/InvoiceList.vue";
import TokenGuide from "../components/token/TokenGuide.vue";

const authStore = useAuthStore();
const p = useTokenPurchase();
const selected = ref<PurchaseTarget>(PACKAGES[1]);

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
    <header class="flex flex-col gap-4 border-b border-black/[0.06] pb-6 sm:flex-row sm:items-end sm:justify-between">
      <div>
        <h1 class="text-[32px] font-semibold leading-[1.1] tracking-[-0.03em] text-[#101820] sm:text-[36px]">
          Token &amp; Paket
        </h1>
        <p class="mt-2 text-[14.5px] text-[#354B60]">
          Pilih paket atau jumlah token satuan, lalu tinjau pratinjau faktur sebelum membayar.
        </p>
      </div>
      <div class="inline-flex items-center gap-3 self-start rounded-lg bg-[#F4F5F7] px-3.5 py-2 text-[13px] font-medium text-[#101820] sm:self-auto">
        <span>Saldo: <strong class="font-semibold tabular-nums">{{ authStore.tokenBalance }} token</strong></span>
        <span class="h-3.5 w-px bg-black/[0.1]" aria-hidden="true"></span>
        <span class="text-[#354B60]">{{ authStore.role === "PREMIUM" ? "Paket Premium" : "Paket Gratis" }}</span>
      </div>
    </header>

    <div class="mt-8 grid grid-cols-1 gap-8 lg:grid-cols-12 lg:items-start">
      <div class="space-y-6 lg:col-span-7">
        <div class="space-y-5 rounded-xl border border-black/[0.05] bg-white p-5 shadow-[0_2px_12px_-4px_rgba(16,24,32,0.06)] sm:p-6">
          <PackageCards :selected-id="selected.id" @choose="onChoose" />
          <div class="border-t border-black/[0.05] pt-5">
            <UnitPurchase :active="selected.id === 'pkg_tokens'" @choose="onChoose" />
          </div>
        </div>
        <InvoiceList :invoices="p.invoices.value" />
      </div>

      <div class="lg:sticky lg:top-6 lg:col-span-5">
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

    <div class="mt-12 border-t border-black/[0.06] pt-8">
      <TokenGuide />
    </div>
  </main>
</template>
