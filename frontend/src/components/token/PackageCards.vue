<script setup lang="ts">
import { PACKAGES, rupiah, type PurchaseTarget } from "../../composables/useTokenPurchase";

defineEmits<{ (e: "choose", t: PurchaseTarget): void }>();
const perToken = (p: { price: number; tokens: number }) => rupiah(Math.round(p.price / p.tokens));
</script>

<template>
  <div class="grid gap-5 md:grid-cols-3">
    <article
      v-for="p in PACKAGES"
      :key="p.id"
      class="flex flex-col rounded-xl border border-black/[0.05] bg-white p-6 shadow-[0_1px_4px_rgba(16,24,32,0.04)] transition-all duration-200 sm:p-7"
    >
      <div class="flex items-center justify-between gap-2">
        <h3 class="text-[17px] font-semibold tracking-[-0.02em]" :class="p.featured ? 'text-[#354B60]' : 'text-[#101820]'">
          {{ p.name }}
        </h3>
        <span v-if="p.featured" class="text-[12px] font-semibold text-[#354B60]">Rekomendasi</span>
      </div>
      <p class="mt-4 text-[48px] font-semibold leading-none tracking-[-0.05em] tabular-nums text-[#101820] sm:text-[54px]">
        {{ p.tokens }}<span class="ml-2 text-[17px] font-medium tracking-normal" :class="p.featured ? 'text-[#354B60]' : 'text-[#7394AC]'">token</span>
      </p>
      <p class="mt-3 text-[14.5px] leading-relaxed text-[#354B60]">{{ p.note }}</p>
      <p class="mt-auto pt-6 text-[24px] font-semibold tracking-[-0.03em] tabular-nums text-[#101820]">{{ rupiah(p.price) }}</p>
      <p class="text-[13px] text-[#354B60]">{{ perToken(p) }} per token</p>
      <button
        type="button"
        class="mt-5 inline-flex h-11 w-full cursor-pointer items-center justify-center rounded-full text-[14.5px] font-semibold focus:outline-none focus-visible:ring-2 focus-visible:ring-[#354B60] focus-visible:ring-offset-2"
        :class="p.featured ? 'vt-btn-dark shadow-[0_10px_24px_-8px_rgba(16,24,32,0.38)]' : 'vt-btn-light'"
        @click="$emit('choose', { id: p.id, name: `Paket ${p.name}`, tokens: p.tokens, price: p.price })"
      >Pilih {{ p.name }}</button>
    </article>
  </div>
</template>
