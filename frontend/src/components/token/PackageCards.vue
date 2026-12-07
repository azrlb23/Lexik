<script setup lang="ts">
import { PACKAGES, rupiah, type PurchaseTarget } from "../../composables/useTokenPurchase";

defineProps<{ selectedId?: string }>();
const emit = defineEmits<{ (e: "choose", t: PurchaseTarget): void }>();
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
        <div class="flex w-full items-center justify-between gap-1.5">
          <span class="text-[14px] font-semibold text-[#101820]">{{ pkg.name }}</span>
          <span v-if="pkg.featured" class="rounded bg-[#101820] px-1.5 py-0.5 text-[10px] font-semibold text-white">Populer</span>
        </div>
        <div class="mt-3">
          <p class="text-[22px] font-semibold tracking-[-0.03em] tabular-nums text-[#101820]">
            {{ pkg.tokens }} <span class="text-[12.5px] font-normal text-[#354B60]">token</span>
          </p>
          <p class="mt-0.5 text-[13.5px] font-semibold tabular-nums text-[#354B60]">{{ rupiah(pkg.price) }}</p>
        </div>
        <p class="mt-2.5 text-[12px] leading-[1.45] text-[#354B60]">{{ pkg.note }}</p>
      </button>
    </div>
  </section>
</template>
