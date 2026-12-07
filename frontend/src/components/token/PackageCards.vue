<script setup lang="ts">
import { PACKAGES, rupiah, type PurchaseTarget } from "../../composables/useTokenPurchase";

defineProps<{ selectedId?: string }>();
const emit = defineEmits<{ (e: "choose", t: PurchaseTarget): void }>();
</script>

<template>
  <section aria-labelledby="paket-judul">
    <div class="flex items-baseline justify-between gap-2">
      <h2 id="paket-judul" class="text-[16px] font-semibold tracking-[-0.02em] text-[#101820]">Pilih paket token</h2>
      <span class="text-[12.5px] text-[#354B60]">Lebih hemat untuk revisi rutin</span>
    </div>
    <div class="mt-3.5 grid gap-3 sm:grid-cols-3">
      <article
        v-for="pkg in PACKAGES"
        :key="pkg.id"
        class="relative flex cursor-pointer flex-col justify-between rounded-xl border p-4 transition-colors duration-150"
        :class="selectedId === pkg.id
          ? 'border-[#101820] bg-[#F8F9FA]'
          : 'border-black/[0.06] bg-white hover:border-black/[0.15]'"
        @click="emit('choose', pkg)"
      >
        <div>
          <div class="flex items-center justify-between gap-1.5">
            <h3 class="text-[15px] font-semibold text-[#101820]">{{ pkg.name }}</h3>
            <span v-if="pkg.featured" class="rounded-md bg-[#101820] px-2 py-0.5 text-[10.5px] font-semibold text-white">Populer</span>
          </div>
          <p class="mt-2.5 text-[24px] font-semibold tracking-[-0.03em] tabular-nums text-[#101820]">
            {{ pkg.tokens }} <span class="text-[13px] font-normal text-[#354B60]">token</span>
          </p>
          <p class="mt-0.5 text-[14px] font-semibold tabular-nums text-[#354B60]">{{ rupiah(pkg.price) }}</p>
          <p class="mt-2 text-[12.5px] leading-[1.45] text-[#354B60]">{{ pkg.note }}</p>
        </div>
        <button
          type="button"
          class="mt-4 h-9 w-full cursor-pointer rounded-lg text-[13px] font-semibold transition-colors focus:outline-none focus-visible:ring-2 focus-visible:ring-[#354B60]"
          :class="selectedId === pkg.id ? 'vt-btn-dark' : 'vt-btn-light'"
          @click.stop="emit('choose', pkg)"
        >{{ selectedId === pkg.id ? "Dipilih" : "Pilih paket" }}</button>
      </article>
    </div>
  </section>
</template>
