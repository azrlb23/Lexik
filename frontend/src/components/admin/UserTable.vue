<script setup lang="ts">
import type { AdminUserItem } from "../../types/admin";

defineProps<{
  users: AdminUserItem[];
  loading?: boolean;
  page: number;
  pages: number;
  total: number;
  search?: string;
  selectedRole?: string;
}>();

const emit = defineEmits<{
  (e: "update:search", v: string): void;
  (e: "update:selectedRole", v: string): void;
  (e: "changePage", v: number): void;
}>();

const ROLES = [
  { key: "", label: "Semua" },
  { key: "FREE", label: "FREE" },
  { key: "PREMIUM", label: "PREMIUM" },
  { key: "ADMIN", label: "ADMIN" },
];

const rolePill = (role: string) => {
  const r = (role || "").toUpperCase();
  if (r === "PREMIUM") return "bg-[#FEF9C3] text-[#B45309]";
  if (r === "ADMIN") return "bg-[#F4F5F7] text-[#101820]";
  return "bg-[#F4F5F7] text-[#354B60]";
};

const statusLabel = (u: AdminUserItem) => (u.is_locked ? "Terkunci" : u.is_active ? "Aktif" : "Nonaktif");
const statusTone = (u: AdminUserItem) => (u.is_locked ? "text-[#B91C1C]" : u.is_active ? "text-[#047857]" : "text-[#354B60]");
const formatDate = (d?: string | null) => (d ? new Date(d).toLocaleDateString("id-ID", { dateStyle: "medium" }) : "-");
const activeChip = "bg-[#101820] text-white";
const idleChip = "border border-black/[0.08] bg-white text-[#354B60] hover:border-black/[0.2] hover:text-[#101820]";
const navCls = "inline-flex h-9 cursor-pointer items-center rounded-full border border-black/[0.08] bg-white px-4 text-[13px] font-semibold text-[#101820] transition-colors hover:border-black/[0.2] focus:outline-none focus-visible:ring-2 focus-visible:ring-[#354B60] disabled:cursor-not-allowed disabled:opacity-40";
</script>

<template>
  <section class="rounded-xl border border-black/[0.06] bg-white p-6 shadow-[0_2px_12px_-4px_rgba(16,24,32,0.06)] sm:p-8" aria-labelledby="users-table-title" :aria-busy="loading">
    <div class="flex flex-col gap-4 sm:flex-row sm:items-end sm:justify-between">
      <div>
        <h2 id="users-table-title" class="text-[20px] font-semibold tracking-[-0.03em] text-[#101820]">Daftar pengguna</h2>
        <p class="mt-1 text-[14px] tabular-nums text-[#354B60]">{{ total.toLocaleString("id-ID") }} pengguna terdaftar</p>
      </div>
      <input
        type="search"
        :value="search || ''"
        placeholder="Cari nama atau email..."
        aria-label="Cari nama atau email pengguna"
        class="w-full border-0 border-b-[3px] border-black/[0.06] bg-transparent py-2 text-[15px] text-[#101820] placeholder-[#354B60]/70 transition-colors duration-150 focus:border-[#354B60] focus:outline-none sm:max-w-xs"
        @input="emit('update:search', ($event.target as HTMLInputElement).value)"
      />
    </div>

    <div class="mt-3.5 flex flex-wrap gap-1.5" role="group" aria-label="Saring peran pengguna">
      <button
        v-for="r in ROLES"
        :key="r.key"
        type="button"
        :aria-pressed="(selectedRole || '') === r.key"
        class="inline-flex h-8 cursor-pointer items-center rounded-lg px-3 text-[12.5px] font-medium transition-colors focus:outline-none focus-visible:ring-2 focus-visible:ring-[#354B60]"
        :class="(selectedRole || '') === r.key ? activeChip : idleChip"
        @click="emit('update:selectedRole', r.key)"
      >
        {{ r.label }}
      </button>
    </div>

    <ul v-if="loading" class="mt-5 divide-y divide-black/[0.06] animate-pulse" role="status" aria-label="Memuat daftar pengguna">
      <li v-for="n in 5" :key="n" class="flex items-center justify-between gap-4 py-4">
        <div class="min-w-0 flex-1 space-y-2"><div class="h-4 w-44 rounded bg-[#EAECEF]" /><div class="h-3 w-56 max-w-full rounded bg-[#F4F5F7]" /></div>
        <div class="flex items-center gap-4"><div class="h-5 w-16 rounded-full bg-[#F4F5F7]" /><div class="h-4 w-12 rounded bg-[#EAECEF]" /></div>
      </li>
    </ul>
    <p v-else-if="users.length === 0" class="py-12 text-center text-[15px] text-[#354B60]">Tidak ada pengguna yang sesuai.</p>

    <ul v-if="!loading && users.length > 0" class="mt-5 divide-y divide-black/[0.06] md:hidden">
      <li v-for="u in users" :key="u.id" class="py-4">
        <div class="flex items-start justify-between gap-3">
          <div class="min-w-0">
            <p class="truncate text-[15px] font-semibold text-[#101820]">{{ u.full_name }}</p>
            <p class="truncate text-[13px] text-[#354B60]">{{ u.email }}</p>
          </div>
          <span class="flex-shrink-0 rounded-full px-2.5 py-0.5 text-[12px] font-semibold" :class="rolePill(u.role)">{{ u.role }}</span>
        </div>
        <div class="mt-2.5 flex flex-wrap items-center justify-between gap-x-4 gap-y-1 text-[13px] tabular-nums text-[#354B60]">
          <span>Token: <strong class="text-[#101820]">{{ u.balance }}</strong> · Trial: <strong class="text-[#101820]">{{ u.ai_trial_remaining }}</strong> · Audit: <strong class="text-[#101820]">{{ u.audit_count }}</strong></span>
          <span class="font-medium" :class="statusTone(u)">{{ statusLabel(u) }}</span>
        </div>
        <p class="mt-1 text-[12px] text-[#354B60]">Terdaftar {{ formatDate(u.created_at) }}</p>
      </li>
    </ul>

    <div v-if="!loading && users.length > 0" class="mt-4 hidden overflow-x-auto md:block">
      <table class="w-full border-collapse text-left text-[13px]">
        <thead>
          <tr class="border-b border-black/[0.06] text-[11.5px] font-semibold uppercase tracking-[0.04em] text-[#354B60]">
            <th class="py-2 pr-4">Pengguna</th>
            <th class="px-3 py-2">Peran</th>
            <th class="px-3 py-2 text-right">Saldo token</th>
            <th class="px-3 py-2 text-right">Trial AI</th>
            <th class="px-3 py-2 text-right">Audit</th>
            <th class="px-3 py-2">Tanggal daftar</th>
            <th class="py-2 pl-3 text-right">Status</th>
          </tr>
        </thead>
        <tbody class="divide-y divide-black/[0.06]">
          <tr v-for="u in users" :key="u.id" class="transition-colors duration-150 hover:bg-[#F4F5F7]/70">
            <td class="py-2.5 pr-4">
              <p class="font-semibold text-[#101820]">{{ u.full_name }}</p>
              <p class="text-[12px] text-[#354B60]">{{ u.email }}</p>
            </td>
            <td class="px-3 py-2.5">
              <span class="inline-block rounded-full px-2 py-0.5 text-[11.5px] font-semibold" :class="rolePill(u.role)">{{ u.role }}</span>
            </td>
            <td class="px-3 py-2.5 text-right font-semibold tabular-nums text-[#101820]">{{ u.balance.toLocaleString("id-ID") }}</td>
            <td class="px-3 py-2.5 text-right tabular-nums text-[#354B60]">{{ u.ai_trial_remaining.toLocaleString("id-ID") }}</td>
            <td class="px-3 py-2.5 text-right tabular-nums text-[#354B60]">{{ u.audit_count.toLocaleString("id-ID") }}</td>
            <td class="px-3 py-2.5 text-[#354B60]">{{ formatDate(u.created_at) }}</td>
            <td class="py-2.5 pl-3 text-right font-semibold" :class="statusTone(u)">{{ statusLabel(u) }}</td>
          </tr>
        </tbody>
      </table>
    </div>

    <div v-if="pages > 1" class="mt-6 flex items-center justify-between gap-3">
      <button type="button" :class="navCls" :disabled="page <= 1" @click="emit('changePage', page - 1)">Sebelumnya</button>
      <span class="text-[14px] tabular-nums text-[#354B60]">{{ page }} / {{ pages }}</span>
      <button type="button" :class="navCls" :disabled="page >= pages" @click="emit('changePage', page + 1)">Berikutnya</button>
    </div>
  </section>
</template>
