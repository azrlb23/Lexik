<script setup lang="ts">
import type { AuditLogItem } from "../../types/admin";

defineProps<{
  logs: AuditLogItem[];
  loading?: boolean;
  page: number;
  pages: number;
  total: number;
  selectedAction?: string;
  selectedResult?: "" | "FAILED";
}>();
const emit = defineEmits<{
  (e: "update:selectedAction", v: string): void;
  (e: "update:selectedResult", v: "" | "FAILED"): void;
  (e: "changePage", v: number): void;
}>();

const FILTERS = [
  { key: "", label: "Semua" },
  { key: "AUTH_LOGIN", label: "Masuk" },
  { key: "AUDIT_SUBMIT", label: "Pemeriksaan" },
  { key: "TOKEN_DEBIT", label: "Token" },
  { key: "BILLING_TOPUP", label: "Pembelian" },
  { key: "DOCUMENT_PURGE", label: "Hapus naskah" },
];
const LABELS: Record<string, string> = {
  SYSTEM_INIT: "Sistem dimulai",
  AUTH_LOGIN: "Masuk akun",
  AUDIT_SUBMIT: "Naskah diperiksa",
  TOKEN_DEBIT: "Token terpakai",
  BILLING_TOPUP: "Pembelian token",
  DOCUMENT_PURGE: "Naskah dihapus",
};
const humanize = (a: string) => a.toLowerCase().replace(/_/g, " ").replace(/^./, (c) => c.toUpperCase());
const actionLabel = (a: string) => LABELS[a] || humanize(a);
const date = (d?: string | null) => (d ? new Date(d).toLocaleString("id-ID", { dateStyle: "medium", timeStyle: "short" }) : "-");
const failed = (r: string) => r.toUpperCase() !== "SUCCESS";
const detail = (l: AuditLogItem): string => {
  const m = l.metadata;
  if (!m) return "";
  const parts: string[] = [];
  if (typeof m.email === "string" && m.email) parts.push(m.email);
  if (typeof m.filename === "string" && m.filename) parts.push(m.filename);
  if (typeof m.reason === "string" && m.reason) parts.push(m.reason);
  if (typeof m.token_cost === "number") parts.push(`${m.token_cost} token`);
  return parts.join(" - ");
};
const activeChip = "bg-[#101820] text-white";
const idleChip = "border border-black/[0.08] bg-white text-[#354B60] hover:border-black/[0.2] hover:text-[#101820]";
const nav = "inline-flex h-9 cursor-pointer items-center rounded-full border border-black/[0.08] bg-white px-4 text-[13px] font-semibold text-[#101820] transition-colors hover:border-black/[0.2] focus:outline-none focus-visible:ring-2 focus-visible:ring-[#354B60] disabled:cursor-not-allowed disabled:opacity-40";
</script>

<template>
  <section class="h-full rounded-xl border border-black/[0.06] bg-white p-5 shadow-[0_2px_12px_-4px_rgba(16,24,32,0.06)] sm:p-6" aria-labelledby="log-judul" :aria-busy="loading">
    <h2 id="log-judul" class="text-[18px] font-semibold tracking-[-0.02em] text-[#101820]">Catatan aktivitas</h2>
    <p class="mt-0.5 text-[13px] tabular-nums text-[#354B60]">{{ total.toLocaleString("id-ID") }} catatan</p>
    <div class="mt-3.5 flex flex-wrap items-center gap-1.5" role="group" aria-label="Saring aktivitas">
      <button v-for="f in FILTERS" :key="f.key" type="button" :aria-pressed="(selectedAction || '') === f.key" class="inline-flex h-8 cursor-pointer items-center rounded-lg px-3 text-[12.5px] font-medium transition-colors focus:outline-none focus-visible:ring-2 focus-visible:ring-[#354B60]" :class="(selectedAction || '') === f.key ? activeChip : idleChip" @click="emit('update:selectedAction', f.key)">{{ f.label }}</button>
      <button type="button" :aria-pressed="selectedResult === 'FAILED'" class="inline-flex h-8 cursor-pointer items-center rounded-lg px-3 text-[12.5px] font-medium transition-colors focus:outline-none focus-visible:ring-2 focus-visible:ring-[#354B60]" :class="selectedResult === 'FAILED' ? activeChip : idleChip" @click="emit('update:selectedResult', selectedResult === 'FAILED' ? '' : 'FAILED')">Gagal saja</button>
    </div>
    <ul v-if="loading" class="mt-3 divide-y divide-black/[0.06] animate-pulse" role="status" aria-label="Memuat catatan aktivitas">
      <li v-for="n in 5" :key="n" class="flex items-center justify-between gap-4 py-4">
        <div class="min-w-0 flex-1 space-y-2"><div class="h-4 w-44 rounded bg-[#EAECEF]" /><div class="h-3 w-64 max-w-full rounded bg-[#F4F5F7]" /></div>
        <div class="h-4 w-16 shrink-0 rounded bg-[#EAECEF]" />
      </li>
    </ul>
    <p v-else-if="logs.length === 0" class="py-12 text-center text-[15px] text-[#354B60]">Belum ada catatan.</p>
    <ul v-else class="mt-3 divide-y divide-black/[0.06]">
      <li v-for="l in logs" :key="l.id" class="flex items-center justify-between gap-4 py-2.5">
        <div class="min-w-0">
          <p class="truncate text-[13.5px] font-semibold text-[#101820]">{{ actionLabel(l.action_type) }}</p>
          <p class="truncate text-[12px] text-[#354B60]">
            {{ date(l.created_at) }}<span v-if="l.actor_ip"> ({{ l.actor_ip }})</span><span v-if="detail(l)"> - {{ detail(l) }}</span>
          </p>
        </div>
        <p class="flex-shrink-0 text-[13px] font-medium" :class="failed(l.action_result) ? 'text-[#B91C1C]' : 'text-[#354B60]'">{{ failed(l.action_result) ? "Gagal" : "Berhasil" }}</p>
      </li>
    </ul>
    <div v-if="pages > 1" class="mt-5 flex items-center justify-between gap-3">
      <button type="button" :class="nav" :disabled="page <= 1" @click="emit('changePage', page - 1)">Sebelumnya</button>
      <span class="text-[14px] tabular-nums text-[#354B60]">{{ page }} / {{ pages }}</span>
      <button type="button" :class="nav" :disabled="page >= pages" @click="emit('changePage', page + 1)">Berikutnya</button>
    </div>
  </section>
</template>
