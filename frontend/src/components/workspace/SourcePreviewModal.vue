<script setup lang="ts">
import { computed, nextTick, ref, toRef, watch } from "vue";
import { useModalA11y } from "../../composables/useModalA11y";
import { auditService } from "../../services/auditService";
import type { MatchedSource, SourcePreviewData } from "../../types";
import { safeHttpUrl } from "../../utils/safeUrl";
import { buildSourceTextSegments } from "../../utils/sourceHighlight";
import { cleanSourceTitle } from "../../utils/sourceTitle";
import { splitOverlapTokens } from "../../utils/textOverlap";

const props = defineProps<{
  open: boolean;
  reportId: string;
  target: { title?: string; corpus_doc_id?: string; source_url?: string; focusSentence?: string } | null;
  sources?: MatchedSource[];
}>();
const emit = defineEmits<{ (e: "close"): void; (e: "select-source", p: { title?: string; corpus_doc_id?: string; source_url?: string }): void }>();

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

const textSegments = computed(() => buildSourceTextSegments(visibleText.value, data.value?.matched_highlights || []));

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
    <Transition name="vt-mac-modal">
      <div v-if="open" class="fixed inset-0 z-[110] flex items-center justify-center bg-[#101820]/45 p-4 backdrop-blur-[2px]" @click.self="emit('close')">
        <div ref="dialogRef" tabindex="-1" role="dialog" aria-modal="true" aria-labelledby="src-preview-title" class="vt-mac-dialog flex max-h-[88vh] w-full max-w-5xl flex-col rounded-2xl border border-black/[0.05] bg-white p-5 shadow-float sm:p-6">
        <div class="flex shrink-0 items-start justify-between gap-4 border-b border-black/[0.05] pb-3">
          <div class="min-w-0 flex-1">
            <p class="text-[12.5px] font-medium text-[#354B60]">{{ data?.category || "Perbandingan Naskah & Sumber" }}</p>
            <h2 id="src-preview-title" :title="data?.title || target?.title || ''" class="mt-0.5 truncate text-[19px] font-semibold leading-snug tracking-[-0.02em] text-[#101820]">{{ cleanSourceTitle(data?.title || target?.title) }}</h2>
          </div>
          <button type="button" aria-label="Tutup pratinjau" class="inline-flex h-9 w-9 shrink-0 cursor-pointer items-center justify-center rounded-full text-[#354B60] transition-colors hover:text-[#101820] focus:outline-none focus-visible:ring-2 focus-visible:ring-[#354B60]" @click="emit('close')">
            <svg class="h-5 w-5" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="M18 6 6 18M6 6l12 12" /></svg>
          </button>
        </div>

        <div v-if="(sources || []).length > 1" class="mt-2.5 flex shrink-0 items-center gap-2">
          <div class="flex shrink-0 items-center gap-1">
            <button type="button" aria-label="Sumber sebelumnya" :disabled="currentSourceIdx <= 0" class="inline-flex h-9 w-9 shrink-0 cursor-pointer items-center justify-center rounded-full text-[#354B60] transition-colors hover:text-[#101820] disabled:cursor-not-allowed disabled:opacity-35 focus:outline-none focus-visible:ring-2 focus-visible:ring-[#354B60]" @click="pickSourceAt(currentSourceIdx - 1)">
              <svg class="h-4 w-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="m15 18-6-6 6-6" /></svg>
            </button>
            <button type="button" aria-label="Sumber berikutnya" :disabled="currentSourceIdx >= (sources || []).length - 1" class="inline-flex h-9 w-9 shrink-0 cursor-pointer items-center justify-center rounded-full text-[#354B60] transition-colors hover:text-[#101820] disabled:cursor-not-allowed disabled:opacity-35 focus:outline-none focus-visible:ring-2 focus-visible:ring-[#354B60]" @click="pickSourceAt(currentSourceIdx + 1)">
              <svg class="h-4 w-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="m9 18 6-6-6-6" /></svg>
            </button>
          </div>
          <div class="relative min-w-0 flex-1">
            <select aria-label="Pilih sumber referensi" :value="currentSourceIdx" class="h-10 w-full cursor-pointer appearance-none rounded-xl bg-[#F4F5F7] pl-3.5 pr-9 text-[13.5px] font-medium text-[#101820] transition-colors hover:bg-[#EAECEF] focus:outline-none focus-visible:ring-2 focus-visible:ring-[#354B60]" @change="pickSourceAt(Number(($event.target as HTMLSelectElement).value))">
              <option v-for="(s, si) in sources" :key="si" :value="si">{{ si + 1 }}/{{ sources!.length }} · {{ cleanSourceTitle(s.title) }} ({{ s.contribution_pct }}%)</option>
            </select>
            <svg class="pointer-events-none absolute right-3 top-1/2 h-4 w-4 -translate-y-1/2 text-[#354B60]" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="m6 9 6 6 6-6" /></svg>
          </div>
        </div>

        <Transition name="vt-mac-alert" mode="out-in">
        <div v-if="loading" key="loading" class="mt-4 grid min-h-[260px] flex-1 grid-cols-1 gap-4 md:grid-cols-2 animate-pulse" role="status" aria-label="Memuat perbandingan">
          <div class="space-y-3 pt-1 md:border-r md:border-black/[0.05] md:pr-5">
            <div class="h-4 w-36 rounded bg-[#EAECEF]" />
            <div v-for="n in 3" :key="n" class="space-y-2 border-t border-black/[0.05] pt-3">
              <div class="h-3 w-12 rounded bg-[#EAECEF]" /><div class="h-3.5 w-full rounded bg-[#F4F5F7]" /><div class="h-3.5 w-5/6 rounded bg-[#F4F5F7]" />
            </div>
          </div>
          <div class="space-y-2.5 pt-1 md:pl-1">
            <div class="mb-3 h-4 w-44 rounded bg-[#EAECEF]" />
            <div v-for="(w, i) in ['w-full', 'w-11/12', 'w-full', 'w-4/5', 'w-full', 'w-10/12', 'w-2/3']" :key="i" class="h-3.5 rounded bg-[#F4F5F7]" :class="w" />
          </div>
        </div>
        <p v-else-if="error" key="error" role="alert" class="py-16 text-center text-[15px] text-[#B91C1C]">{{ error }}</p>
        <div v-else-if="data" key="data" class="mt-3 grid min-h-[260px] flex-1 grid-cols-1 gap-4 overflow-hidden md:grid-cols-2">
          <div class="flex min-h-0 flex-col pt-1 md:border-r md:border-black/[0.05] md:pr-5">
            <p class="mb-2 shrink-0 text-[13px] font-semibold text-[#354B60]">Naskah Anda ({{ data.matched_highlights.length }})</p>
            <div class="flex-1 divide-y divide-black/[0.05] overflow-y-auto pr-1">
              <p v-if="!data.matched_highlights.length" class="text-[13.5px] text-[#354B60]">Tidak ada rincian kalimat tercatat.</p>
              <button v-for="(m, idx) in data.matched_highlights" :key="idx" type="button" class="block w-full cursor-pointer border-l-2 py-2 pl-2.5 pr-1.5 text-left transition-colors focus:outline-none focus-visible:ring-2 focus-visible:ring-[#354B60]" :class="activeIdx === idx ? 'border-[#101820]' : 'border-transparent hover:border-[#7394AC]'" @click="jumpToMatch(idx)">
                <div class="mb-1 flex items-center justify-between text-[12px] font-semibold text-[#354B60]">
                  <span>#{{ idx + 1 }}</span>
                  <span class="tabular-nums text-[#101820]">{{ ((m.similarity > 1 ? m.similarity : m.similarity * 100)).toFixed(0) }}%</span>
                </div>
                <p class="text-[13.5px] leading-relaxed text-[#101820]">
                  <template v-for="(tok, ti) in splitOverlapTokens(m.sentence_text, m.matched_source_text || data.full_text)" :key="ti">
                    <span v-if="tok.match" class="rounded bg-[#FEE2E2]/80 px-0.5">{{ tok.text }}</span>
                    <template v-else>{{ tok.text }}</template>
                  </template>
                </p>
              </button>
            </div>
          </div>

          <div class="flex min-h-0 flex-col pt-1 md:pl-1">
            <p class="mb-2 shrink-0 text-[13px] font-semibold text-[#101820]">Sumber Asli Pembanding</p>
            <div class="flex-1 overflow-y-auto pr-1">
              <p v-if="!data.full_text" class="text-[14px] italic text-[#354B60]">Teks lengkap tidak tersedia secara langsung dari situs eksternal; gunakan tautan di bawah untuk membuka sumber asli.</p>
              <p v-else class="whitespace-pre-wrap text-[14px] leading-[1.75] text-[#101820]">
                <template v-for="(seg, si) in textSegments" :key="si">
                  <mark v-if="seg.matchIdx !== null" :data-preview-match="seg.matchIdx" class="rounded-sm px-0.5 underline decoration-2 underline-offset-4" :class="activeIdx === seg.matchIdx ? 'bg-[#FEF3C7]/75 decoration-[#D97706]' : 'bg-[#F4F5F7] decoration-[#7394AC]/60'">{{ seg.text }}</mark>
                  <template v-else>{{ seg.text }}</template>
                </template>
              </p>
            </div>
          </div>
        </div>
        </Transition>

        <div v-if="safeHttpUrl(data?.source_url)" class="mt-3 flex shrink-0 justify-end border-t border-black/[0.05] pt-3">
          <a :href="safeHttpUrl(data?.source_url)!" target="_blank" rel="noopener noreferrer" class="vt-btn-dark inline-flex h-10 items-center rounded-lg px-5 text-[13.5px] font-semibold">Buka sumber asli</a>
        </div>
      </div>
    </div>
    </Transition>
  </Teleport>
</template>
