<script setup lang="ts">
import { formatDate, isActiveStatus, isFailedStatus, stageLabel, type AuditTaskRow } from "../../composables/useAuditTasks";

withDefaults(defineProps<{ task: AuditTaskRow; allowDelete?: boolean }>(), { allowDelete: true });
defineEmits<{ (e: "open", id: string): void; (e: "cancel", id: string): void; (e: "delete", documentId: string): void }>();

const scoreTone = (s: number) => (s <= 20 ? "text-[#047857]" : s <= 40 ? "text-[#B45309]" : "text-[#B91C1C]");
</script>

<template>
  <li class="flex flex-col gap-3 px-5 py-4 transition-colors hover:bg-[#F7FAFC] sm:flex-row sm:items-center sm:justify-between sm:gap-6">
    <div class="min-w-0 flex-1">
      <p class="truncate text-[15px] font-semibold text-[#101820]">{{ task.title }}</p>
      <p class="mt-0.5 text-[13px] text-[#354B60]">
        {{ formatDate(task.createdAt) }} &middot; {{ task.depth === "FULL" ? "Audit penuh" : "Pindai cepat" }}
      </p>
    </div>

    <div class="flex items-center justify-between gap-4 sm:justify-end">
      <div class="min-w-[110px] sm:text-right">
        <template v-if="isActiveStatus(task.status)">
          <p class="text-[13.5px] font-semibold tabular-nums text-[#354B60]">Diproses {{ task.progress }}%</p>
          <p class="text-[12px] text-[#354B60]">{{ stageLabel(task.stage) }}</p>
        </template>
        <span v-else-if="isFailedStatus(task.status)" class="inline-flex items-center rounded-full bg-[#FEE2E2] px-2.5 py-0.5 text-[12.5px] font-semibold text-[#B91C1C]">
          {{ task.status === "CANCELLED" ? "Dibatalkan" : "Gagal" }}
        </span>
        <template v-else>
          <p class="text-[20px] font-semibold leading-none tabular-nums tracking-[-0.02em]" :class="task.score !== null ? scoreTone(task.score) : 'text-[#354B60]'">
            {{ task.score !== null ? task.score.toFixed(1).replace(".", ",") + "%" : "-" }}
          </p>
          <p class="mt-0.5 text-[12px] text-[#354B60]">kemiripan</p>
        </template>
      </div>

      <div class="flex items-center gap-2">
        <button
          v-if="isActiveStatus(task.status)"
          type="button"
          aria-label="Batalkan pemeriksaan"
          title="Batalkan pemeriksaan"
          class="inline-flex h-9 w-9 cursor-pointer items-center justify-center rounded-full text-[#B91C1C] transition-colors hover:bg-[#FEE2E2] focus:outline-none focus-visible:ring-2 focus-visible:ring-[#354B60]"
          @click="$emit('cancel', task.id)"
        >
          <svg class="h-4 w-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
            <circle cx="12" cy="12" r="10" />
            <rect x="9" y="9" width="6" height="6" rx="1" />
          </svg>
        </button>
        <button
          v-else-if="task.status === 'SUCCESS'"
          type="button"
          aria-label="Buka laporan"
          title="Buka laporan"
          class="inline-flex h-9 w-9 cursor-pointer items-center justify-center rounded-full text-[#354B60] transition-colors hover:text-[#101820] focus:outline-none focus-visible:ring-2 focus-visible:ring-[#354B60]"
          @click="$emit('open', task.id)"
        >
          <svg class="h-4 w-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M18 13v6a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h6" /><polyline points="15 3 21 3 21 9" /><line x1="10" y1="14" x2="21" y2="3" /></svg>
        </button>
        <button
          v-if="allowDelete !== false && task.documentId && !isActiveStatus(task.status)"
          type="button"
          aria-label="Hapus naskah"
          title="Hapus naskah"
          class="inline-flex h-9 w-9 cursor-pointer items-center justify-center rounded-full text-[#354B60] transition-colors hover:bg-[#FEE2E2] hover:text-[#B91C1C] focus:outline-none focus-visible:ring-2 focus-visible:ring-[#354B60]"
          @click="$emit('delete', task.documentId)"
        >
          <svg class="h-4 w-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
            <path d="M3 6h18" />
            <path d="M19 6v14c0 1-1 2-2 2H7c-1 0-2-1-2-2V6" />
            <path d="M8 6V4c0-1 1-2 2-2h4c1 0 2 1 2 2v2" />
            <line x1="10" x2="10" y1="11" y2="17" />
            <line x1="14" x2="14" y1="11" y2="17" />
          </svg>
        </button>
      </div>
    </div>
  </li>
</template>
