<script setup lang="ts">
import type { AdminTransactionItem } from "../../types/admin";

defineProps<{
  transactions: AdminTransactionItem[];
  loading?: boolean;
  page?: number;
  pages?: number;
  total?: number;
  selectedStatus?: string;
}>();

const emit = defineEmits<{
  (e: "update:selectedStatus", v: string): void;
  (e: "changePage", v: number): void;
}>();

const STATUS_FILTERS = [
  { key: "", label: "Semua" },
  { key: "PAID", label: "Lunas" },
  { key: "PENDING", label: "Menunggu" },
  { key: "FAILED", label: "Gagal" },
];

const LABELS: Record<string, string> = {
  PAID: "Lunas",
  SETTLEMENT: "Lunas",
  PENDING: "Menunggu",
  EXPIRED: "Kedaluwarsa",
  FAILED: "Gagal",
  CANCEL: "Dibatalkan",
  CHALLENGE: "Ditinjau",
};

const norm = (s: string) => (s || "").toUpperCase();
const rupiah = (n: number) => `Rp ${(n || 0).toLocaleString("id-ID")}`;
const date = (d?: string | null) => (d ? new Date(d).toLocaleString("id-ID", { dateStyle: "medium", timeStyle: "short" }) : "-");
const label = (s: string) => LABELS[norm(s)] || s;
const tone = (s: string) => {
  const st = norm(s);
  if (st === "PAID" || st === "SETTLEMENT") return "text-[#047857]";
  if (st === "PENDING") return "text-[#B45309]";
  return "text-[#B91C1C]";
};
const title = (t: AdminTransactionItem) =>
  t.package_name ? `${t.package_name}${t.token_amount ? ` (${t.token_amount} token)` : ""}` : t.order_id;
const activeChip = "bg-[#101820] text-white";
const idleChip = "border border-black/[0.08] bg-white text-[#354B60] hover:border-black/[0.2] hover:text-[#101820]";
const navCls = "inline-flex h-9 cursor-pointer items-center rounded-full border border-black/[0.08] bg-white px-4 text-[13px] font-semibold text-[#101820] transition-colors hover:border-black/[0.2] focus:outline-none focus-visible:ring-2 focus-visible:ring-[#354B60] disabled:cursor-not-allowed disabled:opacity-40";
</script>

<template>
  <section class="h-full rounded-xl border border-black/[0.06] bg-white p-5 shadow-[0_2px_12px_-4px_rgba(16,24,32,0.06)] sm:p-6" aria-labelledby="trx-judul" :aria-busy="loading">
    <h2 id="trx-judul" class="text-[18px] font-semibold tracking-[-0.02em] text-[#101820]">Transaksi terbaru</h2>
    <p v-if="typeof total === 'number'" class="mt-0.5 text-[13px] tabular-nums text-[#354B60]">{{ total.toLocaleString("id-ID") }} transaksi</p>

    <div class="mt-3.5 flex flex-wrap gap-1.5" role="group" aria-label="Saring status transaksi">
      <button
        v-for="f in STATUS_FILTERS"
        :key="f.key"
        type="button"
        :aria-pressed="(selectedStatus || '') === f.key"
        class="inline-flex h-8 cursor-pointer items-center rounded-lg px-3 text-[12.5px] font-medium transition-colors focus:outline-none focus-visible:ring-2 focus-visible:ring-[#354B60]"
        :class="(selectedStatus || '') === f.key ? activeChip : idleChip"
        @click="emit('update:selectedStatus', f.key)"
      >
        {{ f.label }}
      </button>
    </div>

    <ul v-if="loading" class="mt-3 divide-y divide-black/[0.06] animate-pulse" role="status" aria-label="Memuat daftar transaksi">
      <li v-for="n in 5" :key="n" class="flex items-center justify-between gap-4 py-4">
        <div class="min-w-0 flex-1 space-y-2"><div class="h-4 w-48 rounded bg-[#EAECEF]" /><div class="h-3 w-60 max-w-full rounded bg-[#F4F5F7]" /></div>
        <div class="space-y-1.5 text-right"><div class="ml-auto h-4 w-24 rounded bg-[#EAECEF]" /><div class="ml-auto h-3 w-14 rounded bg-[#F4F5F7]" /></div>
      </li>
    </ul>
    <p v-else-if="transactions.length === 0" class="py-12 text-center text-[15px] text-[#354B60]">Belum ada transaksi.</p>
    <ul v-else class="mt-3 divide-y divide-black/[0.06]">
      <li v-for="t in transactions" :key="t.order_id" class="flex items-center justify-between gap-4 py-2.5">
        <div class="min-w-0">
          <p class="truncate text-[13.5px] font-semibold text-[#101820]">{{ title(t) }}</p>
          <p class="truncate text-[12px] text-[#354B60]">{{ t.order_id }} - {{ date(t.paid_at || t.created_at) }}</p>
        </div>
        <div class="flex-shrink-0 text-right">
          <p class="text-[14px] font-semibold tabular-nums text-[#101820]">{{ rupiah(t.gross_amount) }}</p>
          <p class="text-[12px] font-medium" :class="tone(t.status)">{{ label(t.status) }}</p>
        </div>
      </li>
    </ul>

    <div v-if="(pages || 1) > 1" class="mt-5 flex items-center justify-between gap-3">
      <button type="button" :class="navCls" :disabled="(page || 1) <= 1" @click="emit('changePage', (page || 1) - 1)">Sebelumnya</button>
      <span class="text-[14px] tabular-nums text-[#354B60]">{{ page || 1 }} / {{ pages }}</span>
      <button type="button" :class="navCls" :disabled="(page || 1) >= (pages || 1)" @click="emit('changePage', (page || 1) + 1)">Berikutnya</button>
    </div>
  </section>
</template>
