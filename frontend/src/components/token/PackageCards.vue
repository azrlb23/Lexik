<script setup lang="ts">
import { PACKAGES, rupiah, UNIT_PRICE, type PurchaseTarget } from "../../composables/useTokenPurchase";

defineProps<{ selectedId?: string }>();
const emit = defineEmits<{ (e: "choose", t: PurchaseTarget): void }>();

const discountPct = (price: number, tokens: number) => Math.round((1 - price / (tokens * UNIT_PRICE)) * 100);
</script>

<template>
  <section aria-labelledby="paket-judul">
    <h2 id="paket-judul" class="text-[14px] font-semibold text-[#101820]">Pilih paket</h2>
    <div class="mt-3 grid gap-3 sm:grid-cols-3">
      <button
        v-for="pkg in PACKAGES"
        :key="pkg.id"
        type="button"
        class="flex cursor-pointer flex-col justify-between rounded-xl border p-4 text-left transition-colors duration-150 focus:outline-none focus-visible:ring-2 focus-visible:ring-[#354B60]"
        :class="selectedId === pkg.id
          ? 'border-[#101820] bg-[#F8F9FA]'
          : 'border-black/[0.06] bg-white hover:border-black/[0.18]'"
        @click="emit('choose', pkg)"
      >
        <div class="flex w-full items-center justify-between gap-2">
          <span class="text-[13.5px] font-semibold text-[#101820]">{{ pkg.name }}</span>
          <span
            class="flex h-4 w-4 shrink-0 items-center justify-center rounded-full border transition-colors"
            :class="selectedId === pkg.id ? 'border-[#101820] bg-[#101820]' : 'border-black/[0.18] bg-white'"
            aria-hidden="true"
          >
            <span v-if="selectedId === pkg.id" class="h-1.5 w-1.5 rounded-full bg-white"></span>
          </span>
        </div>
        <div class="mt-3">
          <p class="text-[22px] font-semibold tracking-[-0.03em] tabular-nums text-[#101820]">
            {{ pkg.tokens }} <span class="text-[12.5px] font-normal text-[#354B60]">token</span>
          </p>
          <div class="mt-1 flex items-baseline justify-between gap-2">
            <span class="text-[13.5px] font-semibold tabular-nums text-[#354B60]">{{ rupiah(pkg.price) }}</span>
            <span class="text-[11.5px] tabular-nums text-[#7394AC]">Hemat {{ discountPct(pkg.price, pkg.tokens) }}%</span>
          </div>
        </div>
      </button>
    </div>
  </section>
</template>
