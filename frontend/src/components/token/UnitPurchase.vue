<script setup lang="ts">
import { computed, ref } from "vue";
import { UNIT_MIN, UNIT_PRICE, rupiah, type PurchaseTarget } from "../../composables/useTokenPurchase";

const UNIT_MAX = 500;
const emit = defineEmits<{ (e: "choose", t: PurchaseTarget): void }>();
const count = ref(UNIT_MIN);
const rawInput = ref(String(UNIT_MIN));
const total = computed(() => count.value * UNIT_PRICE);
const clamp = (n: number) => Math.min(UNIT_MAX, Math.max(UNIT_MIN, Math.trunc(n)));
const stepBtn = "vt-btn-light flex h-12 w-12 cursor-pointer items-center justify-center rounded-full text-[22px] font-semibold focus:outline-none focus-visible:ring-2 focus-visible:ring-[#0F766E]";

function step(d: number) {
  count.value = clamp(count.value + d);
  rawInput.value = String(count.value);
}

function onInput(event: Event) {
  const val = (event.target as HTMLInputElement).value;
  rawInput.value = val;
  const parsed = Number.parseInt(val, 10);
  if (!Number.isNaN(parsed)) {
    count.value = clamp(parsed);
  }
}

function commitInput() {
  const parsed = Number.parseInt(rawInput.value, 10);
  count.value = Number.isNaN(parsed) ? UNIT_MIN : clamp(parsed);
  rawInput.value = String(count.value);
}

function handleChoose() {
  commitInput();
  emit("choose", { id: "pkg_tokens", name: `${count.value} token satuan`, tokens: count.value, price: total.value, tokenAmount: count.value });
}
</script>

<template>
  <section class="flex flex-col gap-5 border-y border-[#E6ECEB] py-6 lg:flex-row lg:items-center lg:justify-between" aria-labelledby="satuan-judul">
    <div class="max-w-md">
      <h3 id="satuan-judul" class="text-[19px] font-semibold tracking-[-0.025em] text-[#14111C]">Beli sesuai kebutuhan</h3>
      <p class="mt-1 text-[14.5px] leading-relaxed text-[#4B4757]">{{ rupiah(UNIT_PRICE) }} per token, minimal {{ UNIT_MIN }} token (maks. {{ UNIT_MAX }}).</p>
    </div>
    <div class="flex flex-col gap-4 sm:flex-row sm:items-center">
      <div class="flex items-center justify-between gap-2 rounded-full bg-white/75 p-1 shadow-[0_4px_14px_-4px_rgba(20,17,28,0.08)] backdrop-blur-sm">
        <button type="button" :class="stepBtn" aria-label="Kurangi 5 token" @click="step(-5)">&minus;</button>
        <div class="flex items-center gap-1.5 px-2">
          <input
            :value="rawInput"
            type="number"
            :min="UNIT_MIN"
            :max="UNIT_MAX"
            step="1"
            inputmode="numeric"
            aria-label="Jumlah token"
            class="w-16 bg-transparent text-center text-[18px] font-semibold tabular-nums text-[#14111C] [appearance:textfield] focus:outline-none focus-visible:ring-2 focus-visible:ring-[#0F766E] rounded-md [&::-webkit-inner-spin-button]:appearance-none [&::-webkit-outer-spin-button]:appearance-none"
            @input="onInput"
            @change="commitInput"
            @blur="commitInput"
          />
          <span class="text-[15px] font-medium text-[#4B4757]">token</span>
        </div>
        <button type="button" :class="stepBtn" aria-label="Tambah 5 token" @click="step(5)">+</button>
      </div>
      <button
        type="button"
        class="vt-btn-dark inline-flex h-11 cursor-pointer items-center justify-center rounded-full px-7 text-[14.5px] font-semibold shadow-[0_10px_24px_-8px_rgba(17,14,24,0.38)] focus:outline-none focus-visible:ring-2 focus-visible:ring-[#0F766E] focus-visible:ring-offset-2"
        @click="handleChoose"
      >Beli {{ rupiah(total) }}</button>
    </div>
  </section>
</template>
