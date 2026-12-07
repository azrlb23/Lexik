<script setup lang="ts">
import type { InvoiceSummary } from "../../types/admin";

defineProps<{ summary: InvoiceSummary; loading?: boolean }>();

const num = (n: number) => (n || 0).toLocaleString("id-ID");
const rupiah = (n: number) => `Rp ${(n || 0).toLocaleString("id-ID")}`;
</script>

<template>
  <section class="rounded-xl border border-black/[0.06] bg-white p-6 shadow-[0_2px_12px_-4px_rgba(16,24,32,0.06)] sm:p-8" aria-labelledby="inv-summary-title" :aria-busy="loading">
    <h2 id="inv-summary-title" class="text-[20px] font-semibold tracking-[-0.03em] text-[#101820]">Ringkasan transaksi</h2>
    <dl class="mt-5 grid grid-cols-2 gap-x-6 gap-y-5 divide-black/[0.06] sm:grid-cols-3 lg:grid-cols-5 lg:gap-0 lg:divide-x">
      <div class="lg:pr-6">
        <dt class="text-[13px] font-medium text-[#354B60]">Total pendapatan</dt>
        <dd v-if="loading" class="mt-2 h-7 w-28 animate-pulse rounded-lg bg-[#EAECEF]" />
        <dd v-else class="mt-2 text-[22px] font-semibold tracking-[-0.03em] tabular-nums text-[#354B60]">{{ rupiah(summary.total_revenue) }}</dd>
      </div>
      <div class="lg:px-6">
        <dt class="text-[13px] font-medium text-[#354B60]">Lunas</dt>
        <dd v-if="loading" class="mt-2 h-7 w-14 animate-pulse rounded-lg bg-[#EAECEF]" />
        <dd v-else class="mt-2 text-[24px] font-semibold tracking-[-0.03em] tabular-nums text-[#047857]">{{ num(summary.paid) }}</dd>
      </div>
      <div class="lg:px-6">
        <dt class="text-[13px] font-medium text-[#354B60]">Menunggu</dt>
        <dd v-if="loading" class="mt-2 h-7 w-14 animate-pulse rounded-lg bg-[#EAECEF]" />
        <dd v-else class="mt-2 text-[24px] font-semibold tracking-[-0.03em] tabular-nums text-[#354B60]">{{ num(summary.pending) }}</dd>
      </div>
      <div class="lg:px-6">
        <dt class="text-[13px] font-medium text-[#354B60]">Gagal</dt>
        <dd v-if="loading" class="mt-2 h-7 w-14 animate-pulse rounded-lg bg-[#EAECEF]" />
        <dd v-else class="mt-2 text-[24px] font-semibold tracking-[-0.03em] tabular-nums text-[#B91C1C]">{{ num(summary.failed) }}</dd>
      </div>
      <div class="col-span-2 sm:col-span-1 lg:pl-6">
        <dt class="text-[13px] font-medium text-[#354B60]">Paket terlaris</dt>
        <dd v-if="loading" class="mt-2 h-6 w-24 animate-pulse rounded-lg bg-[#EAECEF]" />
        <dd v-else class="mt-2 truncate text-[18px] font-semibold tracking-[-0.02em] text-[#101820]">{{ summary.top_package || "-" }}</dd>
      </div>
    </dl>
  </section>
</template>
