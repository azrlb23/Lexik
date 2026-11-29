<script setup lang="ts">
import { computed, nextTick, ref, toRef, watch } from "vue";
import { useModalA11y } from "../../composables/useModalA11y";
import { auditService } from "../../services/auditService";
import type { MatchedSource, SourcePreviewData } from "../../types";
import { safeHttpUrl } from "../../utils/safeUrl";
import { buildSourceTextSegments } from "../../utils/sourceHighlight";
import { splitOverlapTokens } from "../../utils/textOverlap";

const props = defineProps<{
  open: boolean;
  reportId: string;
  target: { title?: string; corpus_doc_id?: string; source_url?: string; focusSentence?: string } | null;
  sources?: MatchedSource[];
}>();
const emit = defineEmits<{
  (e: "close"): void;
  (e: "select-source", p: { title?: string; corpus_doc_id?: string; source_url?: string }): void;
}>();

const dialogRef = ref<HTMLElement | null>(null);
useModalA11y(toRef(props, "open"), dialogRef, () => emit("close"));
const loading = ref(false);
const error = ref("");
const data = ref<SourcePreviewData | null>(null);
const activeIdx = ref<number | null>(0);
let reqSeq = 0;
const visibleText = computed(() => data.value?.full_text || "");
const currentSourceIdx = computed(() => {
  const list = props.sources || [];
  const t = data.value?.title || props.target?.title;
  return Math.max(0, list.findIndex((s) => s.title === t));
});
function pickSourceAt(idx: number) {
  const s = (props.sources || [])[idx];
  if (s) emit("select-source", { title: s.title, corpus_doc_id: s.corpus_doc_id, source_url: s.source_url });
}

const textSegments = computed(() =>
  buildSourceTextSegments(visibleText.value, data.value?.matched_highlights || [])
);

async function jumpToMatch(idx: number) {
  activeIdx.value = idx;
  await nextTick();
  document.querySelector(`[data-preview-match="${idx}"]`)?.scrollIntoView({ behavior: "smooth", block: "center" });
}

watch(() => [props.open, props.target], async ([isOpen]) => {
  if (!isOpen || !props.target || !props.reportId) return;
  const seq = ++reqSeq;
  loading.value = true; error.value = ""; data.value = null; activeIdx.value = 0;
  try {
    const res = await auditService.getSourcePreview(props.reportId, props.target);
    if (seq !== reqSeq) return;
    data.value = res;
    if (props.target.focusSentence && data.value?.matched_highlights.length) {
      const idx = data.value.matched_highlights.findIndex((m) => m.sentence_text === props.target?.focusSentence);
      await jumpToMatch(idx >= 0 ? idx : 0);
    }
  } catch { if (seq === reqSeq) error.value = "Isi teks sumber pembanding belum bisa dimuat."; }
  finally { if (seq === reqSeq) loading.value = false; }
}, { immediate: true });
</script>

<template>
  <Teleport to="body">
    <div v-if="open" class="fixed inset-0 z-[110] flex items-center justify-center bg-[#14111C]/45 p-4 backdrop-blur-[2px]" @click.self="emit('close')">
      <div ref="dialogRef" tabindex="-1" role="dialog" aria-modal="true" aria-labelledby="src-preview-title" class="flex max-h-[88vh] w-full max-w-5xl flex-col rounded-[32px] bg-white p-6 shadow-float sm:p-8">
        <div class="flex shrink-0 items-start justify-between gap-4 border-b border-[#E8ECEB] pb-4">
          <div class="min-w-0">
            <p class="text-[12.5px] font-medium text-[#0F766E]">{{ data?.category || "Perbandingan Naskah & Sumber" }}</p>
            <h2 id="src-preview-title" class="mt-0.5 text-[19px] font-semibold leading-snug tracking-[-0.02em] text-[#14111C]">{{ data?.title || target?.title || "Sumber Pembanding" }}</h2>
          </div>
          <button type="button" aria-label="Tutup pratinjau" class="vt-btn-light inline-flex h-11 w-11 shrink-0 cursor-pointer items-center justify-center rounded-full focus:outline-none focus-visible:ring-2 focus-visible:ring-[#0F766E]" @click="emit('close')">
            <svg class="h-5 w-5" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="M18 6 6 18M6 6l12 12" /></svg>
          </button>
        </div>

        <div v-if="(sources || []).length > 1" class="mt-3 flex shrink-0 flex-wrap items-center gap-2 rounded-2xl border border-[#E8ECEB] bg-[#F8FAF9] p-2">
          <button type="button" aria-label="Sumber sebelumnya" :disabled="currentSourceIdx <= 0" class="vt-btn-light inline-flex h-11 w-11 shrink-0 cursor-pointer items-center justify-center rounded-full disabled:opacity-40 focus:outline-none focus-visible:ring-2 focus-visible:ring-[#0F766E]" @click="pickSourceAt(currentSourceIdx - 1)">
            <svg class="h-4 w-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="m15 18-6-6 6-6" /></svg>
          </button>
          <select aria-label="Pilih sumber referensi" :value="currentSourceIdx" class="h-11 min-w-0 flex-1 cursor-pointer rounded-xl border border-[#D5ECE8] bg-white px-3 text-[13.5px] font-medium text-[#14111C] focus:outline-none focus-visible:ring-2 focus-visible:ring-[#0F766E]" @change="pickSourceAt(Number(($event.target as HTMLSelectElement).value))">
            <option v-for="(s, si) in sources" :key="si" :value="si">Referensi {{ si + 1 }}/{{ sources!.length }}: {{ s.title }} ({{ s.contribution_pct }}%)</option>
          </select>
          <button type="button" aria-label="Sumber berikutnya" :disabled="currentSourceIdx >= (sources || []).length - 1" class="vt-btn-light inline-flex h-11 w-11 shrink-0 cursor-pointer items-center justify-center rounded-full disabled:opacity-40 focus:outline-none focus-visible:ring-2 focus-visible:ring-[#0F766E]" @click="pickSourceAt(currentSourceIdx + 1)">
            <svg class="h-4 w-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="m9 18 6-6-6-6" /></svg>
          </button>
        </div>

        <p v-if="loading" class="py-16 text-center text-[15px] text-[#4B4757]">Memuat perbandingan naskah dan sumber pembanding...</p>
        <p v-else-if="error" class="py-16 text-center text-[15px] text-[#B91C1C]">{{ error }}</p>
        <div v-else-if="data" class="mt-4 grid min-h-[320px] flex-1 grid-cols-1 gap-4 overflow-hidden md:grid-cols-2">
          <div class="flex min-h-0 flex-col rounded-2xl border border-[#D5ECE8] bg-[#EBF8F6]/50 p-4">
            <p class="mb-3 shrink-0 text-[13px] font-semibold text-[#0F766E]">Naskah Anda ({{ data.matched_highlights.length }} kalimat cocok)</p>
            <div class="flex-1 space-y-2.5 overflow-y-auto pr-1">
              <p v-if="!data.matched_highlights.length" class="text-[13.5px] text-[#5E5A6B]">Tidak ada rincian kalimat tercatat.</p>
              <button v-for="(m, idx) in data.matched_highlights" :key="idx" type="button" class="block w-full cursor-pointer rounded-xl border bg-white p-3.5 text-left transition-colors focus:outline-none focus-visible:ring-2 focus-visible:ring-[#0F766E]" :class="activeIdx === idx ? 'border-[#0F766E] ring-1 ring-[#0F766E]' : 'border-[#E8ECEB] hover:border-[#0F766E]'" @click="jumpToMatch(idx)">
                <div class="mb-1 flex items-center justify-between text-[12px] font-semibold text-[#0F766E]">
                  <span>#{{ idx + 1 }} · {{ m.tier === 'T1' ? 'Kata sama' : 'Makna sama' }}</span>
                  <span class="tabular-nums text-[#14111C]">{{ ((m.similarity > 1 ? m.similarity : m.similarity * 100)).toFixed(0) }}%</span>
                </div>
                <p class="text-[13.5px] leading-relaxed text-[#14111C]">
                  <template v-for="(tok, ti) in splitOverlapTokens(m.sentence_text, m.matched_source_text || data.full_text)" :key="ti">
                    <span v-if="tok.match" class="rounded bg-[#FEE2E2]/80 px-0.5">{{ tok.text }}</span>
                    <template v-else>{{ tok.text }}</template>
                  </template>
                </p>
              </button>
            </div>
          </div>

          <div class="flex min-h-0 flex-col rounded-2xl border border-[#E8ECEB] bg-[#F8FAFC] p-4">
            <p class="mb-3 shrink-0 text-[13px] font-semibold text-[#14111C]">Sumber Asli Pembanding</p>
            <div class="flex-1 overflow-y-auto pr-1">
              <p v-if="!data.full_text" class="text-[14px] italic text-[#5E5A6B]">Teks lengkap tidak tersedia secara langsung dari situs eksternal; gunakan tautan di bawah untuk membuka sumber asli.</p>
              <p v-else class="whitespace-pre-wrap text-[14px] leading-[1.75] text-[#14111C]">
                <template v-for="(seg, si) in textSegments" :key="si">
                  <mark v-if="seg.matchIdx !== null" :data-preview-match="seg.matchIdx" class="rounded px-1 py-0.5" :class="activeIdx === seg.matchIdx ? 'bg-[#FDBA74] ring-2 ring-[#0F766E]' : 'bg-[#FEE2E2]'">{{ seg.text }}</mark>
                  <template v-else>{{ seg.text }}</template>
                </template>
              </p>
            </div>
          </div>
        </div>

        <div v-if="safeHttpUrl(data?.source_url)" class="mt-4 flex shrink-0 justify-end border-t border-[#E8ECEB] pt-4">
          <a :href="safeHttpUrl(data?.source_url)!" target="_blank" rel="noopener noreferrer" class="vt-btn-dark inline-flex h-11 items-center rounded-full px-6 text-[14px] font-semibold">Buka sumber asli</a>
        </div>
      </div>
    </div>
  </Teleport>
</template>
