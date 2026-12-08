<script setup lang="ts">
import { computed } from "vue";
import { rupiah, UNIT_PRICE, type PurchaseTarget } from "../../composables/useTokenPurchase";
import VeriTextLogo from "../common/VeriTextLogo.vue";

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
    <div class="flex items-center justify-between gap-4">
      <div class="flex items-center gap-2">
        <VeriTextLogo :size="18" :show-wordmark="false" />
        <h2 class="text-[17px] font-semibold tracking-[-0.02em] text-[#101820]">Invoice</h2>
      </div>
      <span class="text-[12px] text-[#354B60]">{{ todayLabel }}</span>
    </div>

    <div class="mt-4 border-y border-black/[0.06] py-3.5 text-[13px]">
      <p class="font-medium text-[#101820]">{{ userName || "Pengguna Lexik" }}</p>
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

    <div class="mt-5 flex items-center justify-between gap-3 border-t border-black/[0.05] pt-4">
      <span class="text-[12px] text-[#354B60]">Midtrans Snap</span>
      <button
        type="button"
        :disabled="processing"
        class="vt-btn-dark inline-flex h-9 cursor-pointer items-center justify-center rounded-lg px-5 text-[13px] font-semibold focus:outline-none focus-visible:ring-2 focus-visible:ring-[#354B60] disabled:cursor-not-allowed disabled:opacity-50"
        @click="emit('pay')"
      >
        {{ processing ? "Menyiapkan..." : waitingConfirmation ? "Menunggu..." : "Bayar Sekarang" }}
      </button>
    </div>
  </aside>
</template>
