<script setup lang="ts">
import { computed, nextTick, ref, watch } from "vue";
import type { HeatmapAnnotation } from "../../types";
import { safeHttpUrl } from "../../utils/safeUrl";
import { splitOverlapTokens } from "../../utils/textOverlap";

const props = defineProps<{ selected: HeatmapAnnotation }>();
const emit = defineEmits<{ (e: "preview-source", p: { title?: string; corpus_doc_id?: string; source_url?: string }): void }>();
const showInitialSource = ref(false);
const expandOriginal = ref(false);
const origBodyRef = ref<HTMLElement | null>(null);
const expandedHeight = ref(0);
const isLongOriginal = computed(() => (props.selected.text_snippet || "").length > 220);

const isAiView = computed(() => props.selected.active_view === "AI" || props.selected.tier === "T3" || props.selected.color === "YELLOW");
const isResolved = computed(() => props.selected.color === "RESOLVED_GREEN" || (props.selected as any).match_type === "RESOLVED_GREEN");
const indicatorTheme = computed(() => {
  if (isResolved.value) return { border: "border-[#16A34A]", highlight: "bg-[#DCFCE7]/80" };
  if (isAiView.value) return { border: "border-[#EAB308]", highlight: "bg-[#FEF9C3]/85" };
  if (props.selected.color === "RED" || props.selected.tier === "T1") return { border: "border-[#EF4444]", highlight: "bg-[#FEE2E2]/80" };
  return { border: "border-[#F97316]", highlight: "bg-[#FFEDD5]/85" };
});
const originalTokens = computed(() =>
  !isAiView.value && !isResolved.value && props.selected.matched_source_text
    ? splitOverlapTokens(props.selected.text_snippet || "", props.selected.matched_source_text)
    : null
);
const originalWrapStyle = computed(() => {
  if (!isLongOriginal.value) return {};
  if (expandOriginal.value) return { maxHeight: `${Math.max(expandedHeight.value, 160)}px` };
  return { maxHeight: "4.875em" };
});

async function syncOrigHeight() {
  await nextTick();
  expandedHeight.value = origBodyRef.value?.scrollHeight || 0;
}
async function toggleOriginal() {
  if (!expandOriginal.value) await syncOrigHeight();
  expandOriginal.value = !expandOriginal.value;
}
watch(() => props.selected, () => { showInitialSource.value = false; expandOriginal.value = false; });
watch(() => [props.selected, expandOriginal.value], () => { void syncOrigHeight(); }, { immediate: true });

const pct = (v: number) => (v > 1 ? v : v * 100).toFixed(1).replace(".", ",");
const matchKindLabel = computed(() => (props.selected.tier === "T1" ? "Kata sama" : props.selected.tier === "T2" ? "Makna sama" : "Pola AI"));
const quoteTokens = computed(() => splitOverlapTokens(props.selected.matched_source_text || "", props.selected.text_snippet || ""));
const extraSources = computed(() => props.selected.secondary_sources || []);
const forensicTag = computed(() => {
  const txt = (props.selected.ai_reason || props.selected.reason || "").toLowerCase();
  if (!txt) return null;
  if (/zero-width|homoglyph|manipulasi/.test(txt)) return { label: "Indikasi Manipulasi Karakter (RAID)", tone: "border-[#B91C1C] text-[#B91C1C]" };
  if (/artefak|markdown|chatbot/.test(txt)) return { label: "Artefak Chatbot / Markdown (WP:AISIGNS)", tone: "border-[#B45309] text-[#B45309]" };
  if (/style-shift|pergeseran gaya/.test(txt)) return { label: "Pergeseran Gaya Antar-Bab (Style-Shift)", tone: "border-[#B45309] text-[#B45309]" };
  if (/em-dash|label-titik dua|titik dua|wp:aisigns|triad|enumerasi/.test(txt)) return { label: "Sinyal Struktural AI (WP:AISIGNS)", tone: "border-[#0F766E] text-[#0F766E]" };
  if (/sitasi fiktif|tidak terverifikasi|tidak cocok dengan metadata/.test(txt)) return { label: "Sitasi Tidak Terverifikasi (Crossref/OpenAlex)", tone: "border-[#B91C1C] text-[#B91C1C]" };
  return null;
});
</script>

<template>
  <div class="space-y-4">
    <div>
      <div class="flex items-center justify-between gap-2">
        <p class="text-[13px] font-medium text-[#5E5A6B]">Kalimat di naskah Anda</p>
        <button v-if="isLongOriginal" type="button" class="cursor-pointer rounded text-[12.5px] font-medium text-[#0F766E] hover:underline focus:outline-none focus-visible:ring-2 focus-visible:ring-[#0F766E]" @click="toggleOriginal">
          {{ expandOriginal ? "Ringkas" : "Selengkapnya" }}
        </button>
      </div>
      <div class="mt-2 border-l-2 pl-3" :class="indicatorTheme.border">
        <div :style="originalWrapStyle" class="relative overflow-hidden transition-[max-height] duration-300 ease-[cubic-bezier(0.22,1,0.36,1)] motion-reduce:transition-none">
          <p ref="origBodyRef" class="text-[13.5px] leading-[1.625] text-[#101820]">
            <template v-if="originalTokens">
              <template v-for="(tok, idx) in originalTokens" :key="idx">
                <span v-if="tok.match" class="rounded px-0.5 text-[#101820]" :class="indicatorTheme.highlight">{{ tok.text }}</span>
                <template v-else>{{ tok.text }}</template>
              </template>
            </template>
            <template v-else>{{ selected.text_snippet || "Kalimat terpilih" }}</template>
          </p>
          <div v-if="isLongOriginal" aria-hidden="true" class="pointer-events-none absolute inset-x-0 bottom-0 h-6 bg-gradient-to-t from-white via-white/80 to-transparent transition-opacity duration-200" :class="expandOriginal ? 'opacity-0' : 'opacity-100'" />
        </div>
      </div>
    </div>

    <div v-if="isResolved" class="flex items-center justify-between gap-2 border-t border-black/[0.06] pt-3">
      <p class="inline-flex items-center gap-1.5 text-[13px] font-semibold text-[#047857]"><span class="h-1.5 w-1.5 rounded-full bg-[#16A34A]" aria-hidden="true" />Sudah diperbaiki</p>
      <button v-if="selected.source_title || selected.matched_source_text" type="button" class="cursor-pointer text-[12.5px] font-medium text-[#0F766E] hover:underline" @click="showInitialSource = !showInitialSource">
        {{ showInitialSource ? "Sembunyikan sumber awal" : "Lihat sumber awal" }}
      </button>
    </div>

    <div v-if="!isResolved || showInitialSource" class="space-y-3">
      <div class="flex items-baseline justify-between gap-4">
        <div class="min-w-0">
          <p class="text-[13px] font-medium text-[#5E5A6B]">
            {{ isAiView ? "Indikasi Pola Tulisan AI" : `${matchKindLabel} • ${selected.source_category || "Sumber Pembanding"}` }}
          </p>
          <p class="mt-0.5 line-clamp-3 text-[14px] font-semibold text-[#14111C]">{{ isAiView ? (selected.source_title || "Analisis Gaya Penulisan AI") : (selected.source_title || "Sumber pembanding") }}</p>
        </div>
        <p class="flex-shrink-0 text-[24px] font-semibold leading-none tracking-[-0.03em] tabular-nums text-[#14111C]">{{ pct(isAiView ? (selected.ai_score ?? selected.similarity ?? 0) : (selected.similarity ?? 0)) }}%</p>
      </div>

      <div v-if="isAiView" class="space-y-2">
        <p v-if="forensicTag" class="border-l-2 pl-2.5 text-[12.5px] font-semibold" :class="forensicTag.tone">{{ forensicTag.label }}</p>
        <p class="text-[13.5px] leading-relaxed text-[#4B4757]">{{ selected.ai_reason || selected.reason || "Struktur kalimat seragam atau terindikasi pola penulisan AI." }}</p>
        <a v-if="safeHttpUrl(selected.source_url)" :href="safeHttpUrl(selected.source_url)!" target="_blank" rel="noopener noreferrer" class="inline-block text-[13px] font-medium text-[#0F766E] hover:underline">Periksa tautan DOI</a>
        <span v-else-if="selected.source_url" class="inline-block text-[13px] text-[#5E5A6B]">{{ selected.source_url }}</span>
      </div>
      <div v-else class="space-y-2">
        <p class="text-[13px] font-medium text-[#5E5A6B]">Kutipan pada sumber pembanding</p>
        <div class="mt-2 border-l-2 pl-3" :class="indicatorTheme.border">
          <p v-if="selected.matched_source_text" class="max-h-36 overflow-y-auto pr-1 text-[13.5px] leading-[1.625] text-[#101820]">
            <template v-for="(tok, idx) in quoteTokens" :key="idx">
              <span v-if="tok.match" class="rounded px-0.5 text-[#101820]" :class="indicatorTheme.highlight">{{ tok.text }}</span>
              <template v-else>{{ tok.text }}</template>
            </template>
          </p>
          <p v-else class="text-[13px] italic text-[#5E5A6B]">Kutipan teks tidak tersedia dari sumber; kecocokan berbasis judul/snippet indeks.</p>
        </div>
        <div class="flex flex-wrap items-center gap-3 pt-0.5">
          <button type="button" class="cursor-pointer text-[13px] font-semibold text-[#0F766E] hover:underline" @click="emit('preview-source', { title: selected.source_title, corpus_doc_id: selected.corpus_doc_id || selected.source_chunk_id, source_url: selected.source_url })">Lihat isi teks pembanding</button>
          <a v-if="safeHttpUrl(selected.source_url)" :href="safeHttpUrl(selected.source_url)!" target="_blank" rel="noopener noreferrer" class="text-[13px] font-medium text-[#5E5A6B] hover:text-[#0F766E] hover:underline">Buka sumber</a>
        </div>
      </div>

      <div v-if="!isAiView && extraSources.length" class="space-y-1.5 border-t border-[#E8ECEB] pt-2.5">
        <p class="text-[12px] font-medium text-[#5E5A6B]">Sumber lain yang juga cocok</p>
        <div v-for="(sec, i) in extraSources" :key="i" class="flex items-baseline justify-between gap-2 text-[12.5px]">
          <span class="truncate text-[#4B4757]">{{ sec.source_title || "Sumber pembanding" }}</span>
          <span v-if="sec.similarity" class="flex-shrink-0 font-semibold tabular-nums text-[#5E5A6B]">{{ pct(sec.similarity) }}%</span>
        </div>
      </div>

      <p v-if="isAiView && selected.tier !== 'T3' && selected.source_title" class="text-[12.5px] text-[#5E5A6B]">Juga cocok dengan sumber: {{ selected.source_title }}</p>
      <p v-else-if="!isAiView && selected.ai_flag && selected.ai_reason" class="text-[12.5px] text-[#5E5A6B]">Juga terindikasi pola AI: {{ selected.ai_reason }}</p>
    </div>
  </div>
</template>
