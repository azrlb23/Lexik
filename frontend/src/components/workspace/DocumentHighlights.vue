<script setup lang="ts">
import { computed, nextTick, onUnmounted, reactive, ref, watch } from "vue";
import { auditService } from "../../services/auditService";
import type { HeatmapAnnotation } from "../../types";
import { buildPlainParagraphs, groupPlainPages } from "../../utils/plainPaperPages";
import DocumentFilterPopover from "./DocumentFilterPopover.vue";
import DownloadMenuButton from "./DownloadMenuButton.vue";
import InteractivePaperView from "./InteractivePaperView.vue";
import OoxmlDocumentSheet from "./OoxmlDocumentSheet.vue";

const props = defineProps<{
  reportId?: string; text?: string | null; documentHtml?: string | null;
  annotations: HeatmapAnnotation[]; selected?: HeatmapAnnotation | null; refreshKey?: number;
  exporting?: boolean; exportingDoc?: boolean;
}>();
const emit = defineEmits<{
  (e: "select", a: HeatmapAnnotation): void;
  (e: "mutated", ev: { newCompositeScore?: number; message?: string; aiWarning?: boolean }): void;
  (e: "download"): void;
  (e: "downloadDoc", format: "docx" | "pdf"): void;
}>();

type Kind = "RED" | "ORANGE" | "YELLOW" | "RESOLVED_GREEN";
const layers = reactive<Record<Kind, boolean>>({ RED: true, ORANGE: true, YELLOW: true, RESOLVED_GREEN: true });
const KINDS: { key: Kind; label: string; bg: string }[] = [
  { key: "RED", label: "Kata sama", bg: "bg-[#FEE2E2]" }, { key: "ORANGE", label: "Makna sama", bg: "bg-[#FFEDD5]" },
  { key: "YELLOW", label: "Pola AI", bg: "bg-[#FEF9C3]" }, { key: "RESOLVED_GREEN", label: "Sudah diperbaiki", bg: "bg-[#DCFCE7]" },
];
const mode = ref<"doc" | "pdf">("doc"), onlyHighlighted = ref(false), page = ref(1);
const usePlainFallback = ref(false), pdfUrl = ref(""), pdfLoading = ref(false), pdfError = ref("");

const kindOf = (a: HeatmapAnnotation): Kind =>
  a.color === "RESOLVED_GREEN" || (a as any).match_type === "RESOLVED_GREEN" ? "RESOLVED_GREEN"
    : a.color === "RED" || a.tier === "T1" ? "RED" : a.color === "ORANGE" || a.tier === "T2" ? "ORANGE" : "YELLOW";
const bgOf = (a: HeatmapAnnotation) => KINDS.find((k) => k.key === kindOf(a))!.bg;
const hasAiFlag = (a: HeatmapAnnotation) => kindOf(a) === "YELLOW" || Boolean((a as any).ai_flag);
const isAnnoVisible = (a: HeatmapAnnotation) => layers[kindOf(a)] || (layers.YELLOW && hasAiFlag(a));
const activeBgOf = (a: HeatmapAnnotation) => (layers[kindOf(a)] ? bgOf(a) : layers.YELLOW && hasAiFlag(a) ? "bg-[#FEF9C3]" : "");
function viewOf(a: HeatmapAnnotation): HeatmapAnnotation["active_view"] {
  const k = kindOf(a);
  if ((!layers[k] && layers.YELLOW && hasAiFlag(a)) || k === "YELLOW") return "AI";
  return k === "RED" ? "LEXICAL" : k === "ORANGE" ? "SEMANTIC" : "RESOLVED";
}
const pick = (a: HeatmapAnnotation) => emit("select", { ...a, active_view: viewOf(a) });

const paragraphs = computed(() => buildPlainParagraphs(props.text || "", props.annotations, isAnnoVisible));
const pages = computed(() => groupPlainPages(paragraphs.value, onlyHighlighted.value));
const safePage = computed(() => Math.min(Math.max(1, page.value), Math.max(1, pages.value.length)));
const currentParas = computed(() => pages.value[safePage.value - 1] || []);
const nextHighlightPage = computed(() => {
  const list = pages.value, cur = safePage.value - 1;
  const hit = list.findIndex((p, i) => i > cur && p.some((x) => x.hasActive));
  return hit >= 0 ? hit + 1 : (() => { const b = list.findIndex((p, i) => i < cur && p.some((x) => x.hasActive)); return b >= 0 ? b + 1 : null; })();
});

const revokePdf = () => { if (pdfUrl.value) { window.URL.revokeObjectURL(pdfUrl.value); pdfUrl.value = ""; } };
async function loadPdf() {
  if (!props.reportId || pdfUrl.value || pdfLoading.value) return;
  pdfLoading.value = true; pdfError.value = "";
  try { pdfUrl.value = await auditService.fetchAnnotatedPdfPreviewUrl(props.reportId); }
  catch { pdfError.value = "Pratinjau PDF belum bisa dimuat."; }
  finally { pdfLoading.value = false; }
}
const openTab = (next: "doc" | "pdf") => { mode.value = next; if (next === "pdf") void loadPdf(); };
const jumpNext = () => { if (nextHighlightPage.value) page.value = nextHighlightPage.value; };
function onOoxmlMutated(ev: { newCompositeScore?: number; message?: string; aiWarning?: boolean }) {
  revokePdf();
  if (mode.value === "pdf") void loadPdf();
  emit("mutated", ev);
}

watch(() => props.selected, async (sel) => {
  if (!sel) return;
  mode.value = "doc";
  if (usePlainFallback.value || !props.reportId) {
    const idx = pages.value.findIndex((pg) => pg.some((p) => p.slices.some((s) => s.anno?.start === sel.start && s.anno?.end === sel.end)));
    if (idx >= 0) page.value = idx + 1;
    await nextTick();
    document.querySelector(`[data-anno-start="${sel.start}"]`)?.scrollIntoView({ behavior: "smooth", block: "center" });
  } else {
    await nextTick();
    document.querySelector('[data-ooxml-anno="1"].ring-2')?.scrollIntoView({ behavior: "smooth", block: "center" });
  }
});
watch([() => props.text, onlyHighlighted], () => { page.value = 1; });
watch(() => props.refreshKey, () => { revokePdf(); if (mode.value === "pdf") void loadPdf(); });
watch(() => props.reportId, () => { usePlainFallback.value = false; revokePdf(); if (mode.value === "pdf") void loadPdf(); });
onUnmounted(revokePdf);
</script>

<template>
  <section aria-label="Naskah dengan sorotan" class="rounded-xl border border-black/[0.05] bg-white p-5 shadow-[0_2px_12px_-4px_rgba(16,24,32,0.06)] sm:p-6">
    <div class="mb-3 flex flex-wrap items-center justify-between gap-3 border-b border-black/[0.05] pb-2.5">
      <div class="flex items-center gap-2">
        <DocumentFilterPopover :mode="mode" :layers="layers" :only-highlighted="onlyHighlighted" :kinds="KINDS" @update:mode="openTab" @toggle-layer="(k) => { layers[k] = !layers[k]; }" @update:only-highlighted="onlyHighlighted = $event" />
        <DownloadMenuButton :exporting="exporting" :exporting-doc="exportingDoc" @download="emit('download')" @download-doc="emit('downloadDoc', $event)" />
      </div>
      <div class="flex flex-wrap items-center gap-x-3 gap-y-1 text-[13px] text-[#354B60]">
        <span class="rounded-full bg-[#F4F5F7] px-3 py-1 font-semibold text-[#101820] tabular-nums">{{ annotations.length }} sorotan</span>
        <span v-if="mode === 'doc'">Klik sorotan untuk tulis ulang, atau klik Sunting pada paragraf dan sel tabel</span>
      </div>
    </div>

    <template v-if="mode === 'doc'">
      <OoxmlDocumentSheet v-if="!usePlainFallback && reportId" :report-id="reportId" :selected="selected" :active-bg-of="activeBgOf" :is-visible="isAnnoVisible" :only-highlighted="onlyHighlighted" :refresh-key="refreshKey" @select="pick" @mutated="onOoxmlMutated" @fallback="usePlainFallback = true" />
      <template v-else>
        <InteractivePaperView class="mt-6" :paragraphs="currentParas" :has-text="!!text" :page="safePage" :total-pages="pages.length" :selected="selected" :active-bg-of="activeBgOf" :document-html="documentHtml" :full-text="text" @select="pick" />
        <div v-if="pages.length" class="mt-6 flex flex-wrap items-center justify-between gap-3 border-t border-black/[0.05] pt-4">
          <div class="flex flex-wrap items-center gap-2">
            <button type="button" :disabled="safePage <= 1" aria-label="Halaman sebelumnya" title="Halaman sebelumnya" class="inline-flex h-10 w-10 cursor-pointer items-center justify-center rounded-full bg-[#F4F5F7] text-[#101820] transition-colors duration-200 hover:bg-[#EAECEF] focus:outline-none focus-visible:ring-2 focus-visible:ring-[#354B60] disabled:cursor-not-allowed disabled:opacity-40" @click="page = safePage - 1"><svg class="h-4 w-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="m15 18-6-6 6-6" /></svg></button>
            <span class="px-2 text-[14px] font-medium tabular-nums text-[#101820]">Halaman {{ safePage }} dari {{ pages.length }}</span>
            <button type="button" :disabled="safePage >= pages.length" aria-label="Halaman berikutnya" title="Halaman berikutnya" class="inline-flex h-10 w-10 cursor-pointer items-center justify-center rounded-full bg-[#F4F5F7] text-[#101820] transition-colors duration-200 hover:bg-[#EAECEF] focus:outline-none focus-visible:ring-2 focus-visible:ring-[#354B60] disabled:cursor-not-allowed disabled:opacity-40" @click="page = safePage + 1"><svg class="h-4 w-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="m9 18 6-6-6-6" /></svg></button>
          </div>
          <button type="button" :disabled="!nextHighlightPage" class="inline-flex h-11 cursor-pointer items-center rounded-full bg-[#F4F5F7] px-5 text-[14px] font-semibold text-[#101820] transition-colors duration-200 hover:bg-[#EAECEF] focus:outline-none focus-visible:ring-2 focus-visible:ring-[#354B60] disabled:cursor-not-allowed disabled:opacity-40" @click="jumpNext">Lompat ke sorotan berikutnya</button>
        </div>
      </template>
    </template>
    <div v-else class="mt-2">
      <div v-if="pdfLoading" class="flex h-[740px] flex-col gap-4 rounded-xl bg-[#F4F5F7] p-6 animate-pulse" role="status" aria-label="Memuat pratinjau PDF">
        <div class="h-10 w-full rounded-lg bg-[#D1D5DB]" />
        <div class="mx-auto flex w-full max-w-[620px] flex-1 flex-col gap-3 rounded-lg bg-white p-8 shadow-sm">
          <div class="h-5 w-2/3 rounded bg-[#E5E7EB]" />
          <div class="mt-2 h-3.5 w-full rounded bg-[#EAECEF]" />
          <div class="h-3.5 w-11/12 rounded bg-[#EAECEF]" />
          <div class="h-3.5 w-4/5 rounded bg-[#EAECEF]" />
          <div class="mt-4 h-3.5 w-full rounded bg-[#EAECEF]" />
          <div class="h-3.5 w-5/6 rounded bg-[#EAECEF]" />
        </div>
      </div>
      <p v-else-if="pdfError" class="py-24 text-center text-[15px] text-[#B91C1C]">{{ pdfError }}</p>
      <iframe v-else-if="pdfUrl" :src="pdfUrl" title="Pratinjau PDF teranotasi" class="h-[740px] w-full rounded-[20px] border border-black/[0.05] bg-[#F4F5F7]" />
      <p v-else class="py-24 text-center text-[15px] text-[#354B60]">Pratinjau PDF belum tersedia untuk laporan ini.</p>
    </div>
  </section>
</template>
