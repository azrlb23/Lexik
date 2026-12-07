<script setup lang="ts">
import { computed, ref, watch } from "vue";
import type { HeatmapAnnotation, MatchedSource } from "../../types";
import { cleanSourceTitle } from "../../utils/sourceTitle";
import SourcesFilterPopover, { type SourceFilterKind } from "./SourcesFilterPopover.vue";

const PER_PAGE = 10;
const props = defineProps<{ sources: MatchedSource[]; annotations?: HeatmapAnnotation[] }>();
const emit = defineEmits<{
  (e: "select-annotation", a: HeatmapAnnotation): void;
  (e: "preview-source", p: { title?: string; corpus_doc_id?: string; source_url?: string; focusSentence?: string }): void;
}>();

const filter = ref<SourceFilterKind>("all");
const page = ref(1);
const expanded = ref<Record<string, boolean>>({});
const showAll = ref<Record<string, boolean>>({});

const filteredSources = computed(() => {
  if (filter.value === "web") return props.sources.filter((s) => Boolean(s.source_url));
  if (filter.value === "corpus") return props.sources.filter((s) => !s.source_url);
  return props.sources;
});
watch([() => props.sources, filter], () => { page.value = 1; });

const totalPages = computed(() => Math.max(1, Math.ceil(filteredSources.value.length / PER_PAGE)));
const pagedSources = computed(() => filteredSources.value.slice((page.value - 1) * PER_PAGE, page.value * PER_PAGE));
const pct = (v: number) => (v > 0 && v < 0.1 ? "< 0,1" : Number(v || 0).toFixed(1).replace(".", ","));
const keyOf = (s: MatchedSource, i: number) => `${s.corpus_doc_id || s.title}-${i}`;

function sentencesFor(s: MatchedSource): HeatmapAnnotation[] {
  const list = (props.annotations || []).filter(
    (a) => (a.tier === "T1" || a.tier === "T2") && (a.source_title === s.title || (Boolean(s.source_url) && a.source_url === s.source_url)),
  );
  return [...list].sort((a, b) => (b.similarity || 0) - (a.similarity || 0));
}
function toggleRow(k: string) { expanded.value[k] = !expanded.value[k]; }
</script>

<template>
  <section aria-label="Daftar sumber" class="rounded-xl border border-black/[0.05] bg-white p-5 shadow-[0_2px_12px_-4px_rgba(16,24,32,0.06)] sm:p-6">
    <div class="mb-1 flex flex-wrap items-center justify-between gap-3 border-b border-black/[0.05] pb-2.5">
      <SourcesFilterPopover v-model="filter" />
      <div class="flex flex-wrap items-center gap-x-3 gap-y-1 text-[13px] text-[#354B60]">
        <span class="font-semibold text-[#101820] tabular-nums">Sumber yang mirip ({{ filteredSources.length }})</span>
        <span>Klik baris sumber untuk melihat kalimat cocok</span>
      </div>
    </div>

    <p v-if="filteredSources.length === 0" class="mt-4 text-[15px] text-[#354B60]">Tidak ada sumber yang cocok pada kategori ini.</p>
    <template v-else>
      <ul class="divide-y divide-black/[0.05]">
        <li v-for="(s, i) in pagedSources" :key="keyOf(s, i)" class="py-3.5">
          <div role="button" tabindex="0" class="flex cursor-pointer items-start justify-between gap-4 rounded-xl px-1.5 py-1 focus:outline-none focus-visible:ring-2 focus-visible:ring-[#354B60]" @click="toggleRow(keyOf(s, i))" @keydown.enter.prevent="toggleRow(keyOf(s, i))">
            <div class="min-w-0">
              <div class="flex items-center gap-2 min-w-0">
                <svg v-if="s.source_url" class="h-[15px] w-[15px] shrink-0 text-[#354B60]" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="10" /><path d="M2 12h20" /><path d="M12 2a15.3 15.3 0 0 1 4 10 15.3 15.3 0 0 1-4 10 15.3 15.3 0 0 1-4-10 15.3 15.3 0 0 1 4-10z" /></svg>
                <svg v-else class="h-[15px] w-[15px] shrink-0 text-[#354B60]" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M4 19.5v-15A2.5 2.5 0 0 1 6.5 2H20v20H6.5a2.5 2.5 0 0 1 0-5H20" /></svg>
                <p class="truncate text-[15px] font-semibold leading-snug text-[#101820]" :title="s.title">{{ cleanSourceTitle(s.title) }}</p>
              </div>
              <p class="mt-1 text-[13px] text-[#354B60]">
                {{ s.category || "Arsip" }} · {{ sentencesFor(s).length }} kalimat
                <button type="button" class="ml-2 inline-flex cursor-pointer items-center gap-1 rounded font-semibold text-[#354B60] transition-colors duration-150 hover:text-[#101820] hover:underline focus:outline-none focus-visible:ring-2 focus-visible:ring-[#354B60]" @click.stop="emit('preview-source', { title: s.title, corpus_doc_id: s.corpus_doc_id, source_url: s.source_url })">
                  <span>Bandingkan</span>
                  <svg class="h-3.5 w-3.5" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M5 12h14" /><path d="m12 5 7 7-7 7" /></svg>
                </button>
              </p>
            </div>
            <div class="flex flex-shrink-0 items-center gap-3">
              <p class="text-[18px] font-semibold tabular-nums text-[#B91C1C]">{{ pct(s.contribution_pct) }}%</p>
              <svg class="h-4 w-4 text-[#354B60] transition-transform duration-200" :class="expanded[keyOf(s, i)] ? 'rotate-180' : ''" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="m6 9 6 6 6-6" /></svg>
            </div>
          </div>

          <div v-if="expanded[keyOf(s, i)]" class="mt-2 ml-2 border-l-2 border-[#7394AC] pl-4 divide-y divide-black/[0.05]">
            <p v-if="sentencesFor(s).length === 0" class="py-2 text-[13px] text-[#354B60]">Detail kalimat belum tersedia untuk laporan ini.</p>
            <div v-for="(a, ai) in (showAll[keyOf(s, i)] ? sentencesFor(s) : sentencesFor(s).slice(0, 5))" :key="ai" role="button" tabindex="0" class="flex w-full cursor-pointer items-center justify-between gap-3 rounded-lg px-2 py-2.5 text-left focus:outline-none focus-visible:ring-2 focus-visible:ring-[#354B60]" @click="emit('preview-source', { title: s.title, corpus_doc_id: s.corpus_doc_id, source_url: s.source_url, focusSentence: a.text_snippet })" @keydown.enter.prevent="emit('preview-source', { title: s.title, corpus_doc_id: s.corpus_doc_id, source_url: s.source_url, focusSentence: a.text_snippet })">
              <p class="min-w-0 flex-1 line-clamp-2 text-[13.5px] leading-snug text-[#101820]">{{ a.text_snippet }}</p>
              <div class="shrink-0 flex items-center gap-3">
                <button type="button" class="cursor-pointer rounded text-[12px] font-medium text-[#354B60] transition-colors duration-150 hover:text-[#101820] hover:underline focus:outline-none focus-visible:ring-2 focus-visible:ring-[#354B60]" @click.stop="emit('select-annotation', a)">Lihat di naskah</button>
                <span class="text-[12px] font-semibold tabular-nums text-[#101820]">{{ Math.round(a.similarity > 1 ? a.similarity : a.similarity * 100) }}%</span>
              </div>
            </div>
            <button v-if="sentencesFor(s).length > 5 && !showAll[keyOf(s, i)]" type="button" class="cursor-pointer py-2 text-[13px] font-semibold text-[#354B60] transition-colors duration-150 hover:text-[#101820] hover:underline focus:outline-none focus-visible:ring-2 focus-visible:ring-[#354B60]" @click="showAll[keyOf(s, i)] = true">
              Tampilkan semua ({{ sentencesFor(s).length }} kalimat)
            </button>
          </div>
        </li>
      </ul>
      <div v-if="totalPages > 1" class="mt-4 flex items-center justify-between gap-3 border-t border-black/[0.05] pt-4">
        <button type="button" :disabled="page <= 1" aria-label="Halaman sebelumnya" title="Halaman sebelumnya" class="inline-flex h-10 w-10 cursor-pointer items-center justify-center rounded-full bg-[#F4F5F7] text-[#101820] transition-colors duration-200 hover:bg-[#EAECEF] focus:outline-none focus-visible:ring-2 focus-visible:ring-[#354B60] disabled:cursor-not-allowed disabled:opacity-40" @click="page--"><svg class="h-4 w-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="m15 18-6-6 6-6" /></svg></button>
        <p class="text-[14px] font-medium tabular-nums text-[#354B60]">Halaman {{ page }} dari {{ totalPages }}</p>
        <button type="button" :disabled="page >= totalPages" aria-label="Halaman berikutnya" title="Halaman berikutnya" class="inline-flex h-10 w-10 cursor-pointer items-center justify-center rounded-full bg-[#F4F5F7] text-[#101820] transition-colors duration-200 hover:bg-[#EAECEF] focus:outline-none focus-visible:ring-2 focus-visible:ring-[#354B60] disabled:cursor-not-allowed disabled:opacity-40" @click="page++"><svg class="h-4 w-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="m9 18 6-6-6-6" /></svg></button>
      </div>
    </template>
  </section>
</template>
