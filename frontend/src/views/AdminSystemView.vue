<script setup lang="ts">
import { onMounted } from "vue";
import { useAdminData, useSectionReveal } from "../composables";
import { SystemHealthPanel } from "../components/admin";

const { sectionRef, isVisible } = useSectionReveal({ threshold: 0.06, rootMargin: "0px" });
const { loading, error, health, systemExtras, fetchSystem } = useAdminData();

const num = (n: number) => (n || 0).toLocaleString("id-ID");

onMounted(() => {
  void fetchSystem();
});
</script>

<template>
  <div ref="sectionRef" class="vt-section mx-auto max-w-[1360px] px-4 pb-24 pt-5 text-[#101820] sm:px-6 sm:pt-7" :class="{ 'is-visible': isVisible }">
    <div class="vt-reveal mb-6 flex flex-col gap-5 sm:flex-row sm:items-end sm:justify-between">
      <h1 class="text-[24px] font-semibold leading-[1.18] tracking-[-0.03em] text-[#101820] sm:text-[28px]">
        Kondisi infrastruktur sistem.
      </h1>
      <button type="button" :disabled="loading" class="inline-flex h-11 cursor-pointer items-center justify-center gap-2 rounded-full border border-black/[0.06] bg-white px-6 text-[14.5px] font-semibold text-[#101820] shadow-[0_2px_12px_-4px_rgba(16,24,32,0.06)] transition-colors hover:bg-[#F4F5F7] focus:outline-none focus-visible:ring-2 focus-visible:ring-[#354B60] disabled:cursor-not-allowed disabled:opacity-50" @click="fetchSystem">
        <svg class="h-4 w-4 text-[#354B60]" :class="{ 'animate-spin': loading }" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M21 12a9 9 0 1 1-9-9c2.52 0 4.93 1 6.74 2.74L21 8" /><path d="M21 3v5h-5" /></svg>
        <span>Muat ulang</span>
      </button>
    </div>

    <div v-if="error && !loading" class="vt-reveal mb-6 flex flex-col gap-3 rounded-xl border border-black/[0.06] bg-white p-6 shadow-[0_2px_12px_-4px_rgba(16,24,32,0.06)] sm:flex-row sm:items-center sm:justify-between" role="alert">
      <p class="text-[15px] font-medium text-[#B91C1C]">{{ error }}</p>
      <button type="button" class="inline-flex h-10 cursor-pointer items-center justify-center rounded-full bg-[#101820] px-6 text-[14px] font-semibold text-white transition-colors hover:bg-[#354B60] focus:outline-none focus-visible:ring-2 focus-visible:ring-[#354B60]" @click="fetchSystem">Coba lagi</button>
    </div>

    <div class="space-y-6">
      <div class="vt-reveal vt-d-1"><SystemHealthPanel :health="health" :loading="loading" /></div>

      <section class="vt-reveal vt-d-2 rounded-xl border border-black/[0.06] bg-white p-7 shadow-[0_2px_12px_-4px_rgba(16,24,32,0.06)]" aria-label="Ringkasan antrean dan kesehatan 24 jam" :aria-busy="loading">
        <dl class="grid grid-cols-1 gap-6 divide-black/[0.06] sm:grid-cols-3 sm:gap-0 sm:divide-x">
          <div class="sm:pr-6">
            <dd v-if="loading" class="h-8 w-20 animate-pulse rounded-lg bg-[#EAECEF]" />
            <dd v-else class="text-[32px] font-semibold leading-none tracking-[-0.04em] tabular-nums" :class="systemExtras.failed_audits_24h > 0 ? 'text-[#B91C1C]' : 'text-[#101820]'">
              {{ num(systemExtras.failed_audits_24h) }}
            </dd>
            <dt class="mt-2 text-[14px] text-[#354B60]">audit gagal 24 jam</dt>
          </div>
          <div class="sm:px-6">
            <dd v-if="loading" class="h-8 w-20 animate-pulse rounded-lg bg-[#EAECEF]" />
            <dd v-else class="text-[32px] font-semibold leading-none tracking-[-0.04em] tabular-nums text-[#354B60]">
              {{ num(systemExtras.processing_audits) }}
            </dd>
            <dt class="mt-2 text-[14px] text-[#354B60]">sedang diproses</dt>
          </div>
          <div class="sm:pl-6">
            <dd v-if="loading" class="h-8 w-20 animate-pulse rounded-lg bg-[#EAECEF]" />
            <dd v-else class="text-[32px] font-semibold leading-none tracking-[-0.04em] tabular-nums text-[#101820]">
              {{ num(systemExtras.queued_audits) }}
            </dd>
            <dt class="mt-2 text-[14px] text-[#354B60]">dalam antrean</dt>
          </div>
        </dl>
      </section>
    </div>
  </div>
</template>
