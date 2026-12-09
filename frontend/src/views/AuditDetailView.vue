<script setup lang="ts">
import { computed, ref, onMounted, onUnmounted, watch } from "vue";
import { useRoute } from "vue-router";
import { auditService } from "../services/auditService";
import { useNotification } from "../composables/useNotification";
import type { AuditReport, HeatmapAnnotation, MatchedSource } from "../types";
import ScoreHeader from "../components/workspace/ScoreHeader.vue";
import CoverageNotice from "../components/workspace/CoverageNotice.vue";
import { useSentenceDeepLink } from "../composables/useSentenceDeepLink";
import { forensicNoticeFor } from "../utils/forensicNotice";
import { apiErrorMessage } from "../utils/errorMessage";
import DocumentHighlights from "../components/workspace/DocumentHighlights.vue";
import SourcesPanel from "../components/workspace/SourcesPanel.vue";
import SourcePreviewModal from "../components/workspace/SourcePreviewModal.vue";
import AuditInspectorPanel from "../components/workspace/AuditInspectorPanel.vue";
import { useModalA11y } from "../composables/useModalA11y";

const route = useRoute();
const { showNotification } = useNotification();
const loading = ref(true);
const exporting = ref(false), exportingDoc = ref(false);
const errorMessage = ref("");
const report = ref<AuditReport | null>(null);
const documentText = ref("");
const annotations = ref<HeatmapAnnotation[]>([]);
const sources = ref<MatchedSource[]>([]);
const selected = ref<HeatmapAnnotation | null>(null);
const drawerOpen = ref(false);
const docRefreshKey = ref(0);
const drawerPanelRef = ref<HTMLElement | null>(null);
const isDrawerVisible = computed(() => drawerOpen.value && !!selected.value && !!report.value);
useModalA11y(isDrawerVisible, drawerPanelRef, () => { drawerOpen.value = false; });
const previewOpen = ref(false);
const previewTarget = ref<{ title?: string; corpus_doc_id?: string; source_url?: string; focusSentence?: string } | null>(null);
const openSourcePreview = (p: { title?: string; corpus_doc_id?: string; source_url?: string; focusSentence?: string }) => { previewTarget.value = p; previewOpen.value = true; };
const forensicNotice = computed(() => forensicNoticeFor(annotations.value));
useSentenceDeepLink(route, annotations, selected, drawerOpen);
let timer: ReturnType<typeof setTimeout> | null = null;
let loadSeq = 0;
const UUID_RE = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;

async function load(id: string) {
  if (!id || !UUID_RE.test(id.trim())) {
    errorMessage.value = "ID laporan tidak valid atau format tautan salah.";
    loading.value = false;
    return;
  }
  const seq = ++loadSeq;
  errorMessage.value = "";
  try {
    const s = await auditService.getStatus(id).catch(() => null);
    if (seq !== loadSeq) return;
    if (s?.status === "QUEUED" || s?.status === "PROCESSING") {
      timer = setTimeout(() => load(id), s.status === "QUEUED" ? 3000 : 1500);
      return;
    }
    const data = await auditService.getReport(id);
    if (seq !== loadSeq) return;
    const prevSel = selected.value;
    report.value = data;
    documentText.value = data.document_text || "";
    annotations.value = data.heatmap_annotations || [];
    sources.value = data.matched_sources || [];
    selected.value = prevSel
      ? annotations.value.find(
          (x) => prevSel.start != null && prevSel.end != null && x.start === prevSel.start && x.end === prevSel.end
        ) || (prevSel.sentence_id ? annotations.value.find((x) => x.sentence_id === prevSel.sentence_id) || null : null)
      : null;
  } catch (err: any) {
    if (seq === loadSeq) errorMessage.value = apiErrorMessage(err, "Laporan belum bisa dimuat.");
  } finally {
    if (seq === loadSeq) loading.value = false;
  }
}

async function onApplied(ev: { appliedText: string; newCompositeScore?: number }) {
  const a = selected.value;
  if (!a) return;
  a.color = "RESOLVED_GREEN";
  (a as any).match_type = "RESOLVED_GREEN";
  if (a.text_snippet && documentText.value.includes(a.text_snippet)) {
    documentText.value = documentText.value.replace(a.text_snippet, () => ev.appliedText);
  }
  a.text_snippet = ev.appliedText;
  if (report.value && ev.newCompositeScore !== undefined) report.value.score_composite = ev.newCompositeScore;
  docRefreshKey.value++;
  showNotification("Kalimat baru sudah dipakai di naskah.", "success");
  await load(route.params.id as string);
}

function onDocMutated(ev: { newCompositeScore?: number; message?: string; aiWarning?: boolean }) {
  if (report.value && ev.newCompositeScore !== undefined) report.value.score_composite = ev.newCompositeScore;
  docRefreshKey.value++;
  if (ev.message) showNotification(ev.message, ev.aiWarning ? "info" : "success");
  void load(route.params.id as string);
}

async function download() {
  if (!report.value) return;
  exporting.value = true;
  try { await auditService.downloadPdfReport(report.value.id, report.value.document_title || "Naskah"); showNotification("Sertifikat PDF diunduh.", "success"); }
  catch { showNotification("Sertifikat belum bisa diunduh.", "error"); } finally { exporting.value = false; }
}
async function downloadDoc(fmt: "docx" | "pdf") {
  if (!report.value) return;
  exportingDoc.value = true;
  try { await auditService.downloadRevisedDocument(report.value.id, fmt, report.value.document_title || "Naskah"); showNotification(`Naskah revisi ${fmt.toUpperCase()} diunduh.`, "success"); }
  catch { showNotification("Naskah revisi belum bisa diunduh.", "error"); } finally { exportingDoc.value = false; }
}

onMounted(() => { void load(route.params.id as string); });
onUnmounted(() => { if (timer) clearTimeout(timer); });
watch(() => route.params.id, (id) => {
  if (timer) { clearTimeout(timer); timer = null; }
  drawerOpen.value = false;
  errorMessage.value = "";
  loading.value = true;
  if (id) void load(id as string);
});
</script>

<template>
  <div class="mx-auto max-w-[1360px] px-4 pb-24 pt-6 font-['Helvetica_Neue',Helvetica,Inter,system-ui,sans-serif] text-[#101820] sm:px-6 sm:pt-10">
    <div v-if="loading" class="space-y-4 animate-pulse" role="status" aria-label="Memuat hasil pemeriksaan">
      <div class="h-11 w-11 rounded-full bg-[#EAECEF]" />
      <div class="rounded-xl border border-black/[0.05] bg-white p-6 shadow-[0_2px_12px_-4px_rgba(16,24,32,0.06)] sm:p-7"><div class="h-6 w-1/3 rounded bg-[#E5E7EB]" /><div class="mt-4 h-20 w-44 rounded bg-[#EAECEF]" /></div>
      <div class="h-[460px] rounded-xl border border-black/[0.05] bg-white p-6 shadow-[0_2px_12px_-4px_rgba(16,24,32,0.06)]"><div class="h-9 w-48 rounded bg-[#EAECEF]" /><div class="mt-6 h-72 rounded-lg bg-[#F4F5F7]" /></div>
    </div>
    <div v-else-if="errorMessage || !report" class="mx-auto max-w-md rounded-[32px] border border-black/[0.05] bg-white p-8 text-center shadow-float">
      <h1 class="text-[22px] font-semibold tracking-[-0.03em] text-[#101820]">Laporan tidak ditemukan</h1>
      <p class="mt-2 text-[15px] text-[#354B60]">{{ errorMessage || "Naskah tidak ada atau sudah dihapus." }}</p>
      <router-link to="/riwayat" class="mt-6 inline-flex h-10 cursor-pointer items-center rounded-lg bg-[#101820] px-4 text-[13.5px] font-semibold text-[#F0F5F7] transition-colors duration-200 hover:bg-[#27323F] focus:outline-none focus-visible:ring-2 focus-visible:ring-[#354B60] focus-visible:ring-offset-2">Kembali ke Riwayat</router-link>
    </div>
    <div v-else class="space-y-4">
      <ScoreHeader :title="report.document_title" :composite="report.score_composite ?? 0" :lexical="report.score_lexical" :semantic="report.score_semantic" :stylometric="report.score_stylometric" :forensic-notice="forensicNotice" :sources="sources" :annotations="annotations" />
      <CoverageNotice :note="report.coverage_note" :edited="report.edited_sentences" :unverified="report.edited_unverified" />
      <DocumentHighlights :report-id="report.id" :text="documentText" :document-html="report.document_html" :annotations="annotations" :selected="selected" :refresh-key="docRefreshKey" :exporting="exporting" :exporting-doc="exportingDoc" @select="(a) => { selected = a; drawerOpen = true; }" @mutated="onDocMutated" @download="download" @download-doc="downloadDoc" />
      <SourcesPanel :sources="sources" :annotations="annotations" @select-annotation="(a) => { selected = a; drawerOpen = true; }" @preview-source="openSourcePreview" />
      <SourcePreviewModal :open="previewOpen" :report-id="report.id" :target="previewTarget" :sources="sources" @select-source="openSourcePreview" @close="previewOpen = false" />
    </div>

    <Teleport to="body"><Transition name="vt-mac-modal">
      <div v-if="drawerOpen && selected && report" class="fixed inset-0 z-[100] flex items-center justify-center bg-[#101820]/35 p-4 backdrop-blur-[2px] sm:p-6" role="dialog" aria-modal="true" aria-label="Detail dan Tulis ulang" @click.self="drawerOpen = false" @keydown.esc="drawerOpen = false">
        <div ref="drawerPanelRef" tabindex="-1" class="vt-mac-dialog w-[95vw] max-w-[1140px] max-h-[88vh] overflow-y-auto rounded-[28px] border border-black/[0.05] bg-white p-6 shadow-float sm:p-8">
          <AuditInspectorPanel :report-id="report.id" :selected="selected" :annotations="annotations" :document-text="documentText" :show-close="true" @select="(a) => { selected = a; }" @close="drawerOpen = false" @preview-source="openSourcePreview" @applied="onApplied" />
        </div>
      </div>
    </Transition></Teleport>
  </div>
</template>
