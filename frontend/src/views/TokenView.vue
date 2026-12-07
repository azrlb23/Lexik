<script setup lang="ts">
import BalanceHero from "../components/token/BalanceHero.vue";
import ConfirmPurchase from "../components/token/ConfirmPurchase.vue";
import InvoiceList from "../components/token/InvoiceList.vue";
import PackageCards from "../components/token/PackageCards.vue";
import TokenGuide from "../components/token/TokenGuide.vue";
import UnitPurchase from "../components/token/UnitPurchase.vue";
import { useTokenPurchase } from "../composables/useTokenPurchase";
import { useAuthStore } from "../stores/auth";

const authStore = useAuthStore();
const p = useTokenPurchase();
</script>

<template>
  <div class="mx-auto max-w-[1360px] px-4 pb-24 pt-5 font-['Helvetica_Neue',Helvetica,Inter,system-ui,sans-serif] text-[#101820] sm:px-6 sm:pt-7">
    <h1 class="mb-4 text-[20px] font-semibold tracking-[-0.02em] text-[#101820]">Token &amp; Paket</h1>
    <div class="space-y-8">
      <BalanceHero :balance="authStore.tokenBalance" :role="authStore.role" />
      <PackageCards @choose="(t) => (p.target.value = t)" />
      <UnitPurchase @choose="(t) => (p.target.value = t)" />
      <InvoiceList :invoices="p.invoices.value" />
      <TokenGuide />
    </div>
    <ConfirmPurchase :target="p.target.value" :processing="p.processing.value" @close="p.target.value = null" @confirm="p.confirm" />
  </div>
</template>
