<script setup lang="ts">
import { computed, onMounted, ref, watch } from "vue";
import { reportBlocksService } from "../../services/reportBlocksService";
import type { HeatmapAnnotation } from "../../types";
import type { OoxmlBlock } from "../../types/ooxml";
import { apiErrorMessage } from "../../utils/errorMessage";
import OoxmlParagraphBlock from "./OoxmlParagraphBlock.vue";
import OoxmlTableBlock from "./OoxmlTableBlock.vue";

const props = defineProps<{
  reportId: string;
  selected?: HeatmapAnnotation | null;
  activeBgOf: (a: HeatmapAnnotation) => string;
  isVisible: (a: HeatmapAnnotation) => boolean;
  onlyHighlighted?: boolean;
  refreshKey?: number;
}>();

const emit = defineEmits<{
  (e: "select", a: HeatmapAnnotation): void;
  (e: "mutated", ev: { newCompositeScore?: number; message?: string; aiWarning?: boolean }): void;
  (e: "fallback"): void;
}>();

const page = ref(1), totalPages = ref(1), loading = ref(true);
const busyReset = ref(false), confirmReset = ref(false), errMsg = ref("");
const headers = ref<OoxmlBlock[]>([]), footers = ref<OoxmlBlock[]>([]), blocks = ref<OoxmlBlock[]>([]), defaultFont = ref<string | null>(null);
let loadSeq = 0;

const hasVisibleAnno = (b: OoxmlBlock) => (b.annotations || []).some((a) => props.isVisible(a));
const visibleBlocks = computed(() => (props.onlyHighlighted ? blocks.value.filter(hasVisibleAnno) : blocks.value));
const docFont = computed(() => {
  const f = defaultFont.value || blocks.value.find((b) => b.style?.fontFamily)?.style?.fontFamily;
  if (!f) return undefined;
  if (/times|georgia|cambria|garamond|serif/i.test(f)) return /times new roman/i.test(f) ? '"Times New Roman", Times, Georgia, serif' : `"${f}", "Times New Roman", Times, Georgia, serif`;
  if (/consolas|courier|mono/i.test(f)) return `"${f}", ui-monospace, monospace`;
  return `"${f}", Arial, Helvetica, sans-serif`;
});

async function loadBlocks() {
  if (!props.reportId) return;
  const seq = ++loadSeq;
  loading.value = true;
  errMsg.value = "";
  try {
    const res = await reportBlocksService.getBlocks(props.reportId, page.value, 25);
    if (seq !== loadSeq) return;
    if (!res.has_working_docx || (!res.blocks.length && res.total_blocks === 0)) {
      emit("fallback");
      return;
    }
    totalPages.value = Math.max(1, res.total_pages || 1);
    if (page.value > totalPages.value) { page.value = totalPages.value; return; }
    defaultFont.value = res.default_font || null;
    headers.value = res.headers || [];
    footers.value = res.footers || [];
    blocks.value = res.blocks || [];
  } catch (err: any) {
    if (seq === loadSeq) errMsg.value = apiErrorMessage(err, "Gagal memuat struktur dokumen.");
  } finally {
    if (seq === loadSeq) loading.value = false;
  }
}

function onParaSaved(ev: { aiWarning: boolean; newCompositeScore?: number }) {
  void loadBlocks();
  emit("mutated", {
    newCompositeScore: ev.newCompositeScore, aiWarning: ev.aiWarning,
    message: ev.aiWarning ? "Perubahan disimpan, namun masih ada indikasi pola AI." : "Perubahan blok disimpan dan diperiksa ulang.",
  });
}

async function runReset(blockId: string | null) {
  if (busyReset.value) return;
  busyReset.value = true;
  errMsg.value = "";
  try {
    await reportBlocksService.resetDocument(props.reportId, blockId);
    if (!blockId) confirmReset.value = false;
    await loadBlocks();
    emit("mutated", { message: blockId ? "Blok dikembalikan ke kondisi awal." : "Seluruh naskah dikembalikan ke kondisi awal." });
  } catch (err: any) {
    errMsg.value = apiErrorMessage(err, blockId ? "Gagal mengembalikan blok." : "Gagal mereset seluruh naskah.");
  } finally {
    busyReset.value = false;
  }
}

function onTableUpdated(updated: OoxmlBlock) {
  const idx = blocks.value.findIndex((b) => b.block_id === updated.block_id);
  if (idx >= 0) blocks.value[idx] = updated;
  emit("mutated", { message: "Tabel naskah berhasil diperbarui." });
}

onMounted(() => { void loadBlocks(); });
watch(() => props.reportId, () => { confirmReset.value = false; if (page.value !== 1) page.value = 1; else void loadBlocks(); });
watch([page, () => props.refreshKey], () => { confirmReset.value = false; void loadBlocks(); });
</script>

<template>
  <div class="mt-6">
    <Transition name="vt-mac-alert"><p v-if="errMsg" role="alert" class="mb-4 rounded-2xl border border-[#FECACA] bg-[#FEF2F2] px-4 py-2.5 text-[13px] text-[#991B1B]">{{ errMsg }}</p></Transition>
    <div class="rounded-[24px] border border-[#E8ECEB] bg-[#EEF2F1] p-4 sm:p-8">
      <article class="ooxml-paper mx-auto flex min-h-[1056px] max-w-[816px] flex-col rounded-[6px] border border-[#DCE3E1] bg-white px-6 py-8 shadow-[0_6px_24px_rgba(20,17,28,0.08)] sm:px-[96px] sm:py-[80px]" :style="docFont ? { fontFamily: docFont } : undefined" aria-label="Lembar dokumen terstruktur">
        <div v-if="loading && !blocks.length" class="space-y-4 py-6 animate-pulse" role="status" aria-label="Memuat tata letak dokumen">
          <div class="h-6 w-2/5 rounded bg-[#EAECEF]" />
          <div v-for="(w, i) in ['w-full', 'w-11/12', 'w-4/5', 'w-full', 'w-5/6', 'w-11/12', 'w-3/4']" :key="i" class="h-3.5 rounded bg-[#F4F5F7]" :class="w" />
        </div>
        <template v-else>
          <header v-if="headers.length" class="mb-5 space-y-1.5 border-b border-[#F1F5F9] pb-3">
            <OoxmlParagraphBlock v-for="h in headers" :key="h.block_id" :report-id="reportId" :block="h" :selected="selected" :active-bg-of="activeBgOf" :is-visible="isVisible" @select="emit('select', $event)" @saved="onParaSaved" @reset="runReset($event)" />
          </header>
          <p v-if="!visibleBlocks.length" class="py-20 text-center text-[15px] text-[#4B4757]">Tidak ada bagian tersorot pada halaman ini.</p>
          <div v-else class="flex-1 space-y-2.5 pb-6 text-[15px] leading-[1.75] text-[#14111C]">
            <template v-for="b in visibleBlocks" :key="b.block_id">
              <OoxmlTableBlock v-if="b.type === 'table'" :report-id="reportId" :block="b" :editable="true" @updated="onTableUpdated" @error="(m) => { errMsg = m; }" />
              <OoxmlParagraphBlock v-else :report-id="reportId" :block="b" :selected="selected" :active-bg-of="activeBgOf" :is-visible="isVisible" @select="emit('select', $event)" @saved="onParaSaved" @reset="runReset($event)" />
            </template>
          </div>
          <footer v-if="footers.length" class="mt-auto space-y-1.5 border-t border-[#F1F5F9] pt-3">
            <OoxmlParagraphBlock v-for="f in footers" :key="f.block_id" :report-id="reportId" :block="f" :selected="selected" :active-bg-of="activeBgOf" :is-visible="isVisible" @select="emit('select', $event)" @saved="onParaSaved" @reset="runReset($event)" />
          </footer>
        </template>
      </article>
    </div>
    <div class="mt-3 flex flex-wrap items-center justify-between gap-3 border-t border-black/[0.05] pt-3">
      <div class="flex flex-wrap items-center gap-2">
        <button type="button" :disabled="page <= 1 || loading" aria-label="Halaman sebelumnya" title="Halaman sebelumnya" class="vt-btn-light inline-flex h-10 w-10 cursor-pointer items-center justify-center rounded-full disabled:cursor-not-allowed disabled:opacity-40" @click="page = page - 1"><svg class="h-4 w-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="m15 18-6-6 6-6" /></svg></button>
        <span class="px-2 text-[14px] font-medium tabular-nums text-[#14111C]">Halaman {{ page }} dari {{ totalPages }}</span>
        <button type="button" :disabled="page >= totalPages || loading" aria-label="Halaman berikutnya" title="Halaman berikutnya" class="vt-btn-light inline-flex h-10 w-10 cursor-pointer items-center justify-center rounded-full disabled:cursor-not-allowed disabled:opacity-40" @click="page = page + 1"><svg class="h-4 w-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="m9 18 6-6-6-6" /></svg></button>
      </div>
      <div class="flex items-center gap-2">
        <button v-if="!confirmReset" type="button" :disabled="busyReset" class="h-10 cursor-pointer rounded-lg px-4 text-[13px] font-medium text-[#5E5A6B] transition-colors hover:bg-[#F2F5F4] hover:text-[#14111C] disabled:opacity-40" @click="confirmReset = true">Reset seluruh naskah</button>
        <template v-else>
          <span class="text-[13px] font-medium text-[#991B1B]">Yakin reset?</span>
          <button type="button" :disabled="busyReset" class="vt-btn-dark h-10 cursor-pointer rounded-lg px-4 text-[13px] font-semibold disabled:opacity-50" @click="runReset(null)">{{ busyReset ? "Mereset..." : "Ya, reset" }}</button>
          <button type="button" :disabled="busyReset" class="vt-btn-light h-10 cursor-pointer rounded-lg px-4 text-[13px] font-medium disabled:opacity-50" @click="confirmReset = false">Batal</button>
        </template>
      </div>
    </div>
  </div>
</template>

<style scoped>
.ooxml-paper { letter-spacing: normal; }
.ooxml-paper :deep(p), .ooxml-paper :deep(span), .ooxml-paper :deep(div),
.ooxml-paper :deep(td), .ooxml-paper :deep(th), .ooxml-paper :deep(h1),
.ooxml-paper :deep(h2), .ooxml-paper :deep(h3), .ooxml-paper :deep(li) { font-family: inherit; letter-spacing: normal; }
</style>
