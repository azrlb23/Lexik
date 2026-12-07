<script setup lang="ts">
import { ref } from "vue";
import { useAuthStore } from "../stores/auth";
import { PACKAGES, useTokenPurchase, type PurchaseTarget } from "../composables/useTokenPurchase";
import PackageCards from "../components/token/PackageCards.vue";
import UnitPurchase from "../components/token/UnitPurchase.vue";
import TokenInvoicePreview from "../components/token/TokenInvoicePreview.vue";
import TokenGuide from "../components/token/TokenGuide.vue";

const authStore = useAuthStore();
const p = useTokenPurchase();
const selected = ref<PurchaseTarget>(PACKAGES[1]);
const showGuide = ref(false);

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
      <div class="inline-flex items-center gap-3 rounded-lg bg-[#F4F5F7] px-3 py-1.5 text-[12.5px] font-medium text-[#101820]">
        <span>Saldo: <strong class="font-semibold tabular-nums">{{ authStore.tokenBalance }} token</strong></span>
        <span class="h-3 w-px bg-black/[0.1]" aria-hidden="true"></span>
        <span class="text-[#354B60]">{{ authStore.role === "PREMIUM" ? "Paket Premium" : "Paket Gratis" }}</span>
      </div>
    </header>

    <div class="mt-6 grid grid-cols-1 gap-8 lg:grid-cols-12 lg:items-start">
      <div class="space-y-6 lg:col-span-7">
        <PackageCards :selected-id="selected.id" @choose="onChoose" />
        <UnitPurchase :active="selected.id === 'pkg_tokens'" @choose="onChoose" />
        <div class="pt-1">
          <button
            type="button"
            class="cursor-pointer text-[13px] font-medium text-[#354B60] hover:text-[#101820] hover:underline"
            @click="showGuide = !showGuide"
          >{{ showGuide ? "Sembunyikan cara kerja token" : "Pelajari cara kerja & keuntungan token" }}</button>
        </div>
        <TokenGuide v-if="showGuide" class="border-t border-black/[0.06] pt-6" />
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
  </main>
</template>
