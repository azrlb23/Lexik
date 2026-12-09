<script setup lang="ts">
import { computed, ref } from "vue";
import { rupiah, UNIT_MIN, UNIT_PRICE, type PurchaseTarget } from "../../composables/useTokenPurchase";

defineProps<{ active?: boolean }>();
const emit = defineEmits<{ (e: "choose", t: PurchaseTarget): void }>();

const UNIT_MAX = 500;
const count = ref(10);
const total = computed(() => count.value * UNIT_PRICE);

function selectCurrent() {
  emit("choose", {
    id: "pkg_tokens",
    name: `${count.value} token satuan`,
    tokens: count.value,
    price: total.value,
    tokenAmount: count.value,
  });
}

function step(delta: number) {
  count.value = Math.min(UNIT_MAX, Math.max(UNIT_MIN, count.value + delta));
  selectCurrent();
}

function onInput(e: Event) {
  const raw = Number((e.target as HTMLInputElement).value);
  if (Number.isNaN(raw)) return;
  count.value = Math.min(UNIT_MAX, Math.max(UNIT_MIN, Math.round(raw)));
  selectCurrent();
}
</script>

<template>
  <section aria-labelledby="satuan-judul" class="flex flex-wrap items-center justify-between gap-4 pt-2">
    <div>
      <h2 id="satuan-judul" class="text-[14px] font-semibold text-[#101820]">Token satuan</h2>
      <p class="mt-0.5 text-[12.5px] text-[#354B60]">{{ rupiah(UNIT_PRICE) }} per token, min. {{ UNIT_MIN }} token</p>
    </div>
    <div class="flex items-center gap-2">
      <button
        type="button"
        :disabled="count <= UNIT_MIN"
        aria-label="Kurangi lima token"
        class="flex h-8 w-8 cursor-pointer items-center justify-center rounded-full border border-black/[0.08] bg-white text-[#101820] transition-colors hover:border-black/[0.2] focus:outline-none focus-visible:ring-2 focus-visible:ring-[#354B60] disabled:cursor-not-allowed disabled:opacity-40"
        @click="step(-5)"
      >
        <svg class="h-3.5 w-3.5" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true">
          <path stroke-linecap="round" d="M5 12h14" />
        </svg>
      </button>
      <input
        :value="count"
        type="number"
        :min="UNIT_MIN"
        :max="UNIT_MAX"
        aria-label="Jumlah token satuan"
        class="h-8 w-14 rounded-lg border border-black/[0.08] bg-white text-center text-[14px] font-semibold tabular-nums text-[#101820] focus:border-[#101820] focus:outline-none [appearance:textfield] [&::-webkit-outer-spin-button]:appearance-none [&::-webkit-inner-spin-button]:appearance-none"
        @change="onInput"
      />
      <button
        type="button"
        :disabled="count >= UNIT_MAX"
        aria-label="Tambah lima token"
        class="flex h-8 w-8 cursor-pointer items-center justify-center rounded-full border border-black/[0.08] bg-white text-[#101820] transition-colors hover:border-black/[0.2] focus:outline-none focus-visible:ring-2 focus-visible:ring-[#354B60] disabled:cursor-not-allowed disabled:opacity-40"
        @click="step(5)"
      >
        <svg class="h-3.5 w-3.5" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true">
          <path stroke-linecap="round" d="M12 5v14M5 12h14" />
        </svg>
      </button>
      <button
        type="button"
        class="ml-1 h-8 cursor-pointer rounded-lg px-3.5 text-[12.5px] font-semibold transition-colors focus:outline-none focus-visible:ring-2 focus-visible:ring-[#354B60]"
        :class="active ? 'vt-btn-dark' : 'border border-black/[0.08] bg-white text-[#101820] hover:border-black/[0.2]'"
        @click="selectCurrent"
      >{{ active ? "Dipilih" : "Pilih" }}</button>
    </div>
  </section>
</template>
