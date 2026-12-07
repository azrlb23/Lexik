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
  new Date().toLocaleDateString("id-ID", { day: "numeric", month: "long", year: "numeric" }),
);
const normalSubtotal = computed(() => props.target.tokens * UNIT_PRICE);
const savings = computed(() => Math.max(0, normalSubtotal.value - props.target.price));
const itemLabel = computed(() =>
  props.target.id === "pkg_tokens" ? "Token Satuan" : `Paket ${props.target.name}`,
);
</script>

<template>
  <aside aria-label="Pratinjau faktur pembelian" class="rounded-xl border border-black/[0.05] bg-white p-6 shadow-[0_2px_12px_-4px_rgba(16,24,32,0.06)]">
    <div class="flex items-start justify-between gap-4">
      <div>
        <p class="text-[11.5px] font-semibold uppercase tracking-[0.06em] text-[#354B60]">Pratinjau Faktur</p>
        <h2 class="mt-1 text-[24px] font-semibold tracking-[-0.03em] text-[#101820]">Invoice</h2>
        <p class="mt-0.5 text-[12px] text-[#354B60]">
          Referensi <span class="font-medium text-[#101820]">VT-TOPUP-{{ target.tokens }}T</span>
        </p>
      </div>
      <div class="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg bg-[#101820] text-white" aria-hidden="true">
        <svg class="h-4 w-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
          <path stroke-linecap="round" stroke-linejoin="round" d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
        </svg>
      </div>
    </div>

    <div class="mt-5 grid grid-cols-1 divide-y divide-black/[0.06] rounded-lg border border-black/[0.06] sm:grid-cols-2 sm:divide-x sm:divide-y-0">
      <div class="p-3.5">
        <p class="text-[11px] font-medium text-[#354B60]">Ditagihkan ke</p>
        <p class="mt-1 truncate text-[13.5px] font-semibold text-[#101820]">{{ userName || "Pengguna VeriText" }}</p>
        <p class="truncate text-[12px] text-[#354B60]">{{ userEmail || "-" }}</p>
      </div>
      <div class="p-3.5">
        <p class="text-[11px] font-medium text-[#354B60]">Tanggal &amp; Metode</p>
        <p class="mt-1 text-[13.5px] font-medium text-[#101820]">{{ todayLabel }}</p>
        <p class="text-[12px] text-[#354B60]">Midtrans Snap</p>
      </div>
    </div>

    <div class="mt-4 overflow-hidden rounded-lg border border-black/[0.06]">
      <div class="grid grid-cols-12 border-b border-black/[0.06] bg-[#F8F9FA] px-3.5 py-2 text-[11px] font-semibold text-[#354B60]">
        <span class="col-span-5">Item</span>
        <span class="col-span-2 text-right">QTY</span>
        <span class="col-span-2 text-right">Tarif</span>
        <span class="col-span-3 text-right">Total</span>
      </div>
      <div class="grid grid-cols-12 items-center px-3.5 py-3 text-[12.5px] text-[#101820]">
        <div class="col-span-5 pr-2">
          <p class="font-semibold text-[#101820]">{{ itemLabel }}</p>
          <p class="text-[11.5px] text-[#354B60]">Kredit audit &amp; AI</p>
        </div>
        <span class="col-span-2 text-right tabular-nums text-[#354B60]">{{ target.tokens }}</span>
        <span class="col-span-2 text-right tabular-nums text-[#354B60]">{{ rupiah(UNIT_PRICE) }}</span>
        <span class="col-span-3 text-right font-medium tabular-nums text-[#101820]">{{ rupiah(normalSubtotal) }}</span>
      </div>
    </div>

    <div class="mt-4 ml-auto max-w-[240px] space-y-2 text-[12.5px]">
      <div class="flex items-center justify-between text-[#354B60]">
        <span>Subtotal</span>
        <span class="tabular-nums text-[#101820]">{{ rupiah(normalSubtotal) }}</span>
      </div>
      <div class="flex items-center justify-between text-[#354B60]">
        <span>Hemat paket</span>
        <span class="tabular-nums" :class="savings > 0 ? 'font-medium text-[#047857]' : 'text-[#101820]'">
          {{ savings > 0 ? `-${rupiah(savings)}` : rupiah(0) }}
        </span>
      </div>
      <div class="flex items-center justify-between text-[#354B60]">
        <span>Biaya layanan</span>
        <span class="tabular-nums text-[#101820]">{{ rupiah(0) }}</span>
      </div>
      <div class="flex items-center justify-between border-t border-black/[0.06] pt-2.5 text-[15px] font-semibold text-[#101820]">
        <span>Total</span>
        <span class="tabular-nums">{{ rupiah(target.price) }}</span>
      </div>
    </div>

    <button
      type="button"
      :disabled="processing"
      class="vt-btn-dark mt-6 inline-flex h-10 w-full cursor-pointer items-center justify-center rounded-lg px-4 text-[13.5px] font-semibold focus:outline-none focus-visible:ring-2 focus-visible:ring-[#354B60] disabled:cursor-not-allowed disabled:opacity-50"
      @click="emit('pay')"
    >
      {{ processing ? "Menyiapkan pembayaran..." : waitingConfirmation ? "Menunggu konfirmasi..." : `Bayar ${rupiah(target.price)}` }}
    </button>
    <p class="mt-2.5 text-center text-[11.5px] text-[#354B60]">
      Saldo token otomatis bertambah setelah pembayaran berhasil.
    </p>
  </aside>
</template>
