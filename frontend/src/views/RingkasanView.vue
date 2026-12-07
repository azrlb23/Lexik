<script setup lang="ts">
import { computed } from "vue";
import { useRouter } from "vue-router";
import ActiveAudits from "../components/ringkasan/ActiveAudits.vue";
import SummaryCards from "../components/ringkasan/SummaryCards.vue";
import RiwayatRow from "../components/riwayat/RiwayatRow.vue";
import { useSectionReveal } from "../composables";
import { useAuditTasks } from "../composables/useAuditTasks";
import { useAuthStore } from "../stores/auth";

const router = useRouter();
const authStore = useAuthStore();
const { sectionRef, isVisible } = useSectionReveal({ threshold: 0.06, rootMargin: "0px" });
const { total, loading, activeTasks, doneTasks, cancel } = useAuditTasks();

const recent = computed(() => doneTasks.value.slice(0, 3));
const average = computed(() => {
  const scores = doneTasks.value.map((t) => t.score).filter((s): s is number => s !== null);
  return scores.length ? scores.reduce((a, b) => a + b, 0) / scores.length : null;
});
</script>

<template>
  <div ref="sectionRef" class="vt-section mx-auto max-w-[1360px] px-4 pb-24 pt-5 font-['Helvetica_Neue',Helvetica,Inter,system-ui,sans-serif] text-[#101820] sm:px-6 sm:pt-7" :class="{ 'is-visible': isVisible }">
    <h1 class="mb-4 text-[20px] font-semibold tracking-[-0.02em] text-[#101820]">Ringkasan</h1>

    <div class="space-y-5">
      <SummaryCards :balance="authStore.tokenBalance" :total="total" :done="doneTasks.length" :average="average" :role="authStore.role" />
      <ActiveAudits :tasks="activeTasks" />

      <section class="vt-reveal vt-d-2 overflow-hidden rounded-xl border border-black/[0.05] bg-white shadow-[0_2px_12px_-4px_rgba(16,24,32,0.06)]" aria-labelledby="terakhir-judul">
        <div class="flex items-center justify-between gap-4 border-b border-black/[0.05] bg-[#F7FAFC]/60 px-5 py-3.5">
          <h2 id="terakhir-judul" class="text-[19px] font-semibold tracking-[-0.025em] text-[#101820]">Terakhir diperiksa</h2>
          <router-link to="/riwayat" class="inline-flex h-9 cursor-pointer items-center rounded-full px-3 text-[13.5px] font-semibold text-[#354B60] transition-colors hover:bg-[#F4F5F7] focus:outline-none focus-visible:ring-2 focus-visible:ring-[#354B60]">Lihat semua</router-link>
        </div>
        <ul v-if="loading" class="divide-y divide-black/[0.05] animate-pulse" role="status" aria-label="Memuat riwayat terbaru">
          <li v-for="n in 3" :key="n" class="flex flex-col gap-3 px-5 py-4 sm:flex-row sm:items-center sm:justify-between sm:gap-6">
            <div class="min-w-0 flex-1 space-y-2"><div class="h-4 w-56 max-w-full rounded bg-[#EAECEF]" /><div class="h-3 w-40 rounded bg-[#F4F5F7]" /></div>
            <div class="flex items-center justify-between gap-4 sm:justify-end">
              <div class="space-y-1.5 sm:text-right"><div class="h-5 w-14 rounded bg-[#EAECEF] sm:ml-auto" /><div class="h-3 w-16 rounded bg-[#F4F5F7]" /></div>
              <div class="h-9 w-9 rounded-full bg-[#F4F5F7]" />
            </div>
          </li>
        </ul>
        <p v-else-if="recent.length === 0" class="py-10 text-center text-[14.5px] text-[#354B60]">Belum ada hasil. Mulai dengan mengunggah naskah pertama Anda.</p>
        <ul v-else class="divide-y divide-black/[0.05]">
          <RiwayatRow v-for="t in recent" :key="t.id" :task="t" :allow-delete="false" @open="(id) => router.push(`/audits/${id}`)" @cancel="cancel" />
        </ul>
      </section>
    </div>
  </div>
</template>
