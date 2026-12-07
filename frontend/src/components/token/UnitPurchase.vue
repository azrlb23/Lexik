<script setup lang="ts">
import { computed, ref } from "vue";
import { rupiah, UNIT_MIN, UNIT_PRICE, type PurchaseTarget } from "../../composables/useTokenPurchase";

const props = defineProps<{ active?: boolean }>();
const emit = defineEmits<{ (e: "choose", t: PurchaseTarget): void }>();

const UNIT_MAX = 500;
const count = ref(10);
const total = computed(() => count.value * UNIT_PRICE);

function buildTarget(): PurchaseTarget {
  return { id: "pkg_tokens", name: `${count.value} token satuan`, tokens: count.value, price: total.value, tokenAmount: count.value };
}

function step(delta: number) {
  const next = Math.min(UNIT_MAX, Math.max(UNIT_MIN, count.value + delta));
  count.value = next;
  if (props.active) emit("choose", buildTarget());
}

function onInput(e: Event) {
  const raw = Number((e.target as HTMLInputElement).value);
  if (Number.isNaN(raw)) return;
  count.value = Math.min(UNIT_MAX, Math.max(UNIT_MIN, Math.round(raw)));
  if (props.active) emit("choose", buildTarget());
}
</script>

<template>
  <section
    aria-labelledby="satuan-judul"
    class="rounded-xl border p-4 transition-colors duration-150"
    :class="active ? 'border-[#101820] bg-[#F8F9FA]' : 'border-black/[0.06] bg-white'"
  >
    <div class="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
      <div>
        <h2 id="satuan-judul" class="text-[16px] font-semibold tracking-[-0.02em] text-[#101820]">Atau beli token satuan</h2>
        <p class="mt-0.5 text-[13px] text-[#354B60]">
          {{ rupiah(UNIT_PRICE) }} per token, minimal {{ UNIT_MIN }} token.
        </p>
      </div>
      <div class="flex items-center gap-2.5">
        <button
          type="button"
          :disabled="count <= UNIT_MIN"
          aria-label="Kurangi lima token"
          class="vt-btn-light flex h-9 w-9 cursor-pointer items-center justify-center rounded-full focus:outline-none focus-visible:ring-2 focus-visible:ring-[#354B60] disabled:cursor-not-allowed disabled:opacity-40"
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
          class="h-9 w-16 rounded-lg border border-black/[0.08] bg-white text-center text-[15px] font-semibold tabular-nums text-[#101820] focus:border-[#101820] focus:outline-none"
          @change="onInput"
        />
        <button
          type="button"
          :disabled="count >= UNIT_MAX"
          aria-label="Tambah lima token"
          class="vt-btn-light flex h-9 w-9 cursor-pointer items-center justify-center rounded-full focus:outline-none focus-visible:ring-2 focus-visible:ring-[#354B60] disabled:cursor-not-allowed disabled:opacity-40"
          @click="step(5)"
        >
          <svg class="h-3.5 w-3.5" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true">
            <path stroke-linecap="round" d="M12 5v14M5 12h14" />
          </svg>
        </button>
        <button
          type="button"
          class="ml-1 h-9 cursor-pointer rounded-lg px-4 text-[13px] font-semibold transition-colors focus:outline-none focus-visible:ring-2 focus-visible:ring-[#354B60]"
          :class="active ? 'vt-btn-dark' : 'vt-btn-light'"
          @click="emit('choose', buildTarget())"
        >{{ active ? "Dipilih" : rupiah(total) }}</button>
      </div>
    </div>
  </section>
</template>
