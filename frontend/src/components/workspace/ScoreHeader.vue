<script setup lang="ts">
import { computed } from "vue";
import { evaluateAuditVerdict } from "../../utils/auditVerdict";
import type { HeatmapAnnotation, MatchedSource } from "../../types";

const props = defineProps<{
  title?: string | null;
  composite: number;
  lexical?: number | null;
  semantic?: number | null;
  stylometric?: number | null;
  forensicNotice?: string | null;
  sources?: MatchedSource[];
  annotations?: HeatmapAnnotation[];
}>();

const verdict = computed(() => evaluateAuditVerdict(props.composite, props.sources, props.annotations));
const fmt = (n?: number | null) => (n === null || n === undefined ? "-" : `${n.toFixed(0)}%`);
const parts = computed(() => [
  { label: "Kata sama", value: fmt(props.lexical), dot: "bg-[#EF4444]" },
  { label: "Makna sama", value: fmt(props.semantic), dot: "bg-[#F97316]" },
  { label: "Pola tulisan AI", value: fmt(props.stylometric), dot: "bg-[#EAB308]" },
]);
</script>

<template>
  <div class="space-y-3">
    <router-link
      to="/riwayat"
      aria-label="Kembali ke Riwayat"
      title="Kembali ke Riwayat"
      class="inline-flex h-10 w-10 cursor-pointer items-center justify-center rounded-full bg-white text-[#101820] shadow-[0_1px_4px_rgba(16,24,32,0.10)] transition-all duration-200 hover:-translate-x-0.5 hover:bg-[#FAFAFB] focus:outline-none focus-visible:ring-2 focus-visible:ring-[#354B60] focus-visible:ring-offset-2"
    >
      <svg class="h-4 w-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M15 18l-6-6 6-6" /></svg>
    </router-link>
    <header class="pb-3">
      <div class="grid gap-7 lg:grid-cols-[1fr_auto] lg:items-end">
        <div class="min-w-0">
          <h1 class="truncate text-[22px] font-semibold tracking-[-0.03em] text-[#101820] sm:text-[28px]">{{ title || "Naskah" }}</h1>
          <p v-if="forensicNotice" class="mt-2 border-l-2 border-[#D97706] pl-3 text-[13px] font-medium text-[#B45309]">{{ forensicNotice }}</p>
          <p class="mt-3 flex flex-wrap items-baseline gap-x-4">
            <span class="text-[88px] font-semibold leading-none tracking-[-0.06em] tabular-nums text-[#101820] sm:text-[112px]">{{ composite.toFixed(0) }}<span class="text-[40px] tracking-[-0.04em]">%</span></span>
            <span class="text-[18px] font-semibold" :class="verdict.tone">{{ verdict.text }}</span>
          </p>
          <p class="text-[14px] text-[#354B60]">kemiripan keseluruhan</p>
          <p v-if="verdict.triggerNote" class="mt-1 text-[13px] font-medium text-[#B45309]">{{ verdict.triggerNote }}</p>
        </div>
        <dl class="grid grid-cols-3 gap-5 border-t border-black/[0.05] pb-1 pt-5 sm:gap-8 lg:border-t-0 lg:pt-0">
          <div v-for="p in parts" :key="p.label">
            <dd class="text-[26px] font-semibold leading-none tracking-[-0.03em] tabular-nums text-[#101820]">{{ p.value }}</dd>
            <dt class="mt-2 flex items-center gap-1.5 text-[13px] text-[#354B60]"><span class="h-2 w-2 shrink-0 rounded-full" :class="p.dot" aria-hidden="true" />{{ p.label }}</dt>
          </div>
        </dl>
      </div>
    </header>
  </div>
</template>
