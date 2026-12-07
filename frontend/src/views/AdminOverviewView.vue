<script setup lang="ts">
import { onMounted } from "vue";
import { useAdminData, useSectionReveal } from "../composables";
import { GlobalAnalyticsCards, RoleDistribution, TrendChart } from "../components/admin";

const { sectionRef, isVisible } = useSectionReveal({ threshold: 0.06, rootMargin: "0px" });
const { loading, error, analytics, overviewExtras, health, fetchOverview } = useAdminData();

const isHealthy = (s?: string) => ["HEALTHY", "OPERATIONAL", "RUNNING"].includes((s || "").toUpperCase());
const num = (n: number) => (n || 0).toLocaleString("id-ID");

onMounted(() => {
  void fetchOverview();
});
</script>

<template>
  <div ref="sectionRef" class="vt-section mx-auto max-w-[1360px] px-4 pb-24 pt-5 text-[#101820] sm:px-6 sm:pt-7" :class="{ 'is-visible': isVisible }">
    <div class="vt-reveal mb-6 flex flex-col gap-5 sm:flex-row sm:items-end sm:justify-between">
      <h1 class="text-[24px] font-semibold leading-[1.18] tracking-[-0.03em] text-[#101820] sm:text-[28px]">
        Kondisi sistem, hanya dibaca.
      </h1>
      <button type="button" :disabled="loading" class="inline-flex h-11 cursor-pointer items-center justify-center gap-2 rounded-full border border-black/[0.06] bg-white px-6 text-[14.5px] font-semibold text-[#101820] shadow-[0_2px_12px_-4px_rgba(16,24,32,0.06)] transition-colors hover:bg-[#F4F5F7] focus:outline-none focus-visible:ring-2 focus-visible:ring-[#354B60] disabled:cursor-not-allowed disabled:opacity-50" @click="fetchOverview">
        <svg class="h-4 w-4 text-[#354B60]" :class="{ 'animate-spin': loading }" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M21 12a9 9 0 1 1-9-9c2.52 0 4.93 1 6.74 2.74L21 8" /><path d="M21 3v5h-5" /></svg>
        <span>Muat ulang</span>
      </button>
    </div>

    <div v-if="error && !loading" class="vt-reveal mb-6 flex flex-col gap-3 rounded-xl border border-black/[0.06] bg-white p-6 shadow-[0_2px_12px_-4px_rgba(16,24,32,0.06)] sm:flex-row sm:items-center sm:justify-between" role="alert">
      <p class="text-[15px] font-medium text-[#B91C1C]">{{ error }}</p>
      <button type="button" class="inline-flex h-10 cursor-pointer items-center justify-center rounded-full bg-[#101820] px-6 text-[14px] font-semibold text-white transition-colors hover:bg-[#354B60] focus:outline-none focus-visible:ring-2 focus-visible:ring-[#354B60]" @click="fetchOverview">Coba lagi</button>
    </div>

    <div class="space-y-6">
      <div class="vt-reveal vt-d-1"><GlobalAnalyticsCards :data="analytics" :loading="loading" /></div>

      <section class="vt-reveal vt-d-2 rounded-xl border border-black/[0.06] bg-white p-7 shadow-[0_2px_12px_-4px_rgba(16,24,32,0.06)]" aria-label="Metrik aktivitas tambahan" :aria-busy="loading">
        <dl class="grid grid-cols-1 gap-6 divide-black/[0.06] sm:grid-cols-3 sm:gap-0 sm:divide-x">
          <div class="sm:pr-6">
            <dd v-if="loading" class="h-8 w-20 animate-pulse rounded-lg bg-[#EAECEF]" />
            <dd v-else class="text-[32px] font-semibold leading-none tracking-[-0.04em] tabular-nums text-[#101820]">{{ num(overviewExtras.new_users_7d) }}</dd>
            <dt class="mt-2 text-[14px] text-[#354B60]">pengguna baru 7 hari</dt>
          </div>
          <div class="sm:px-6">
            <dd v-if="loading" class="h-8 w-20 animate-pulse rounded-lg bg-[#EAECEF]" />
            <dd v-else class="text-[32px] font-semibold leading-none tracking-[-0.04em] tabular-nums text-[#101820]">{{ num(overviewExtras.audits_today) }}</dd>
            <dt class="mt-2 text-[14px] text-[#354B60]">pemeriksaan hari ini</dt>
          </div>
          <div class="sm:pl-6">
            <dd v-if="loading" class="h-8 w-24 animate-pulse rounded-lg bg-[#EAECEF]" />
            <dd v-else class="text-[32px] font-semibold leading-none tracking-[-0.04em] tabular-nums text-[#354B60]">{{ num(overviewExtras.tokens_spent_30d) }}</dd>
            <dt class="mt-2 text-[14px] text-[#354B60]">token terpakai 30 hari</dt>
          </div>
        </dl>
      </section>

      <div class="vt-reveal vt-d-3 grid gap-6 xl:grid-cols-3">
        <TrendChart :trends="overviewExtras.trends" :loading="loading" class="xl:col-span-2" />
        <RoleDistribution :distribution="overviewExtras.role_distribution" :loading="loading" />
      </div>

      <div class="vt-reveal vt-d-4 flex flex-wrap items-center justify-between gap-3 rounded-xl border border-black/[0.06] bg-white px-7 py-4 shadow-[0_2px_12px_-4px_rgba(16,24,32,0.06)]">
        <div class="flex flex-wrap items-center gap-x-6 gap-y-2 text-[14px] text-[#354B60]">
          <span class="inline-flex items-center gap-1.5">
            Basis Data:
            <span v-if="loading" class="inline-block h-4 w-16 animate-pulse rounded bg-[#EAECEF]" />
            <strong v-else class="font-semibold" :class="health.database_status === 'UNKNOWN' ? 'text-[#354B60]' : isHealthy(health.database_status) ? 'text-[#047857]' : 'text-[#B91C1C]'">
              {{ health.database_status === 'UNKNOWN' ? "Tidak diketahui" : isHealthy(health.database_status) ? "Normal" : "Terganggu" }}
            </strong>
          </span>
          <span class="inline-flex items-center gap-1.5">
            Antrean Pemeriksaan:
            <span v-if="loading" class="inline-block h-4 w-16 animate-pulse rounded bg-[#EAECEF]" />
            <strong v-else class="font-semibold" :class="health.redis_status === 'UNKNOWN' ? 'text-[#354B60]' : isHealthy(health.redis_status) ? 'text-[#047857]' : 'text-[#B91C1C]'">
              {{ health.redis_status === 'UNKNOWN' ? "Tidak diketahui" : isHealthy(health.redis_status) ? "Normal" : "Terganggu" }}
            </strong>
          </span>
        </div>
        <router-link to="/admin/sistem" class="text-[14px] font-semibold text-[#354B60] transition-colors hover:text-[#101820] hover:underline focus:outline-none focus-visible:ring-2 focus-visible:ring-[#354B60]">Lihat detail sistem</router-link>
      </div>
    </div>
  </div>
</template>
