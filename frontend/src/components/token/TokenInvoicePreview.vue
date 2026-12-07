<script setup lang="ts">
import { computed } from "vue";
import { rupiah, UNIT_PRICE, type PurchaseTarget } from "../../composables/useTokenPurchase";

const props = defineProps<{
  target: PurchaseTarget;
  userName: string;
  userEmail: string;
  processing: boolean;
  waitingConfirmation: boolean;
}>();

const emit = defineEmits<{ (e: "pay"): void }>();

const todayLabel = computed(() =>
  new Date().toLocaleDateString("id-ID", { day: "numeric", month: "short", year: "numeric" }),
);
const normalSubtotal = computed(() => props.target.tokens * UNIT_PRICE);
const savings = computed(() => Math.max(0, normalSubtotal.value - props.target.price));
const itemLabel = computed(() =>
  props.target.id === "pkg_tokens" ? "Token Satuan" : `Paket ${props.target.name}`,
);
</script>

<template>
  <aside aria-label="Ringkasan faktur" class="rounded-xl border border-black/[0.06] bg-white p-6 shadow-[0_2px_12px_-4px_rgba(16,24,32,0.06)]">
    <div class="flex items-baseline justify-between gap-4">
      <h2 class="text-[18px] font-semibold tracking-[-0.02em] text-[#101820]">Invoice</h2>
      <span class="text-[12px] text-[#354B60]">{{ todayLabel }}</span>
    </div>

    <div class="mt-4 border-y border-black/[0.06] py-3.5 text-[13px]">
      <p class="font-medium text-[#101820]">{{ userName || "Pengguna VeriText" }}</p>
      <p class="mt-0.5 text-[12px] text-[#354B60]">{{ userEmail || "-" }}</p>
    </div>

    <div class="mt-4 space-y-2.5 text-[13px]">
      <div class="flex items-baseline justify-between gap-4">
        <div>
          <p class="font-semibold text-[#101820]">{{ itemLabel }}</p>
          <p class="text-[12px] text-[#354B60]">{{ target.tokens }} token</p>
        </div>
        <span class="font-medium tabular-nums text-[#101820]">{{ rupiah(normalSubtotal) }}</span>
      </div>
      <div v-if="savings > 0" class="flex items-center justify-between text-[12.5px]">
        <span class="text-[#354B60]">Hemat paket</span>
        <span class="font-medium tabular-nums text-[#047857]">-{{ rupiah(savings) }}</span>
      </div>
    </div>

    <div class="mt-4 flex items-baseline justify-between border-t border-black/[0.06] pt-3.5">
      <span class="text-[13.5px] font-medium text-[#354B60]">Total</span>
      <span class="text-[20px] font-semibold tracking-[-0.02em] tabular-nums text-[#101820]">{{ rupiah(target.price) }}</span>
    </div>

    <button
      type="button"
      :disabled="processing"
      class="vt-btn-dark mt-5 inline-flex h-10 w-full cursor-pointer items-center justify-center rounded-lg px-4 text-[13.5px] font-semibold focus:outline-none focus-visible:ring-2 focus-visible:ring-[#354B60] disabled:cursor-not-allowed disabled:opacity-50"
      @click="emit('pay')"
    >
      {{ processing ? "Menyiapkan..." : waitingConfirmation ? "Menunggu konfirmasi..." : `Bayar ${rupiah(target.price)}` }}
    </button>
  </aside>
</template>
