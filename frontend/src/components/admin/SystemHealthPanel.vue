<script setup lang="ts">
import { computed } from "vue";
import type { SystemHealthMetrics } from "../../types/admin";

const props = defineProps<{ health: SystemHealthMetrics; loading?: boolean }>();

const ok = (s?: string) => ["HEALTHY", "OPERATIONAL", "RUNNING"].includes((s || "").toUpperCase());
const unknown = (s?: string) => !s || s.toUpperCase() === "UNKNOWN";
const num = (n: number) => (n || 0).toLocaleString("id-ID");

const cards = computed(() => {
  const dbUnknown = unknown(props.health.database_status);
  const dbOk = ok(props.health.database_status);
  const redisUnknown = unknown(props.health.redis_status);
  const redisOk = ok(props.health.redis_status);
  const workers = props.health.celery_workers ?? 0;
  const aiReady = dbOk && (workers > 0 || redisOk);
  const workerTone = workers > 0 ? "text-[#047857]" : redisUnknown ? "text-[#354B60]" : "text-[#B91C1C]";

  return [
    {
      label: "Basis data",
      value: dbUnknown ? "Tidak diketahui" : dbOk ? "Normal" : "Terganggu",
      tone: dbUnknown ? "text-[#354B60]" : dbOk ? "text-[#047857]" : "text-[#B91C1C]",
      hint: `${(props.health.db_latency_ms || 0).toFixed(1).replace(".", ",")} ms`,
    },
    {
      label: "Redis & Cache",
      value: redisUnknown ? "Tidak diketahui" : redisOk ? "Normal" : "Terganggu",
      tone: redisUnknown ? "text-[#354B60]" : redisOk ? "text-[#047857]" : "text-[#B91C1C]",
      hint: props.health.redis_mem_mb != null ? `${props.health.redis_mem_mb.toFixed(1).replace(".", ",")} MB memori` : "Broker & cache",
    },
    {
      label: "Worker & Antrean",
      value: `${num(workers)} worker aktif`,
      tone: workerTone,
      hint: `${num(props.health.celery_active_tasks)} berjalan, ${num(props.health.queue_depth || 0)} mengantre`,
    },
    {
      label: "Mesin AI",
      value: dbUnknown && redisUnknown ? "Tidak diketahui" : aiReady ? "Aktif" : "Siaga",
      tone: dbUnknown && redisUnknown ? "text-[#354B60]" : aiReady ? "text-[#047857]" : "text-[#B45309]",
      hint: aiReady ? "Gateway LLM aktif" : "Menunggu layanan inti",
    },
    {
      label: "Pemeriksaan tercatat",
      value: num(props.health.total_audits),
      tone: "text-[#101820]",
      hint: "Total audit tersimpan",
    },
    {
      label: "Dokumen pembanding",
      value: num(props.health.total_corpus_docs),
      tone: "text-[#101820]",
      hint: `${num(props.health.total_vector_chunks)} potongan makna`,
    },
  ];
});
</script>

<template>
  <section class="rounded-xl border border-black/[0.06] bg-white p-7 shadow-[0_2px_12px_-4px_rgba(16,24,32,0.06)] sm:p-9" aria-labelledby="sehat-judul" :aria-busy="loading">
    <h2 id="sehat-judul" class="text-[22px] font-semibold tracking-[-0.03em] text-[#101820]">Kondisi sistem</h2>
    <dl class="mt-5 grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
      <div v-for="c in cards" :key="c.label" class="rounded-xl border border-black/[0.06] bg-[#F4F5F7]/70 p-5">
        <dt class="text-[13px] font-medium text-[#354B60]">{{ c.label }}</dt>
        <template v-if="loading">
          <dd class="mt-2 h-7 w-28 animate-pulse rounded bg-[#EAECEF]" />
          <div class="mt-2 h-3.5 w-24 animate-pulse rounded bg-[#EAECEF]/70" />
        </template>
        <template v-else>
          <dd class="mt-2 text-[22px] font-semibold tracking-[-0.03em] tabular-nums" :class="c.tone">
            {{ c.value }}
          </dd>
          <p v-if="c.hint" class="mt-1 text-[13px] text-[#354B60]">{{ c.hint }}</p>
        </template>
      </div>
    </dl>
  </section>
</template>
