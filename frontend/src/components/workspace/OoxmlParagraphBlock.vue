<script setup lang="ts">
import { computed, ref, type CSSProperties } from "vue";
import RichTextEditor from "./RichTextEditor.vue";
import { reportBlocksService } from "../../services/reportBlocksService";
import type { HeatmapAnnotation } from "../../types/audit";
import type { OoxmlBlock } from "../../types/ooxml";
import { apiErrorMessage } from "../../utils/errorMessage";

const props = defineProps<{
  reportId: string; block: OoxmlBlock; selected?: HeatmapAnnotation | null;
  activeBgOf: (a: HeatmapAnnotation) => string; isVisible: (a: HeatmapAnnotation) => boolean;
}>();
const emit = defineEmits<{
  (e: "select", a: HeatmapAnnotation): void;
  (e: "saved", ev: { blockId: string; text: string; html: string; aiWarning: boolean; aiReason?: string | null; newCompositeScore?: number }): void;
  (e: "reset", blockId: string): void;
}>();

const editing = ref(false), draftHtml = ref(""), draftTocTitle = ref(""), draftTocPage = ref(""), saving = ref(false), errMsg = ref(""), aiWarn = ref("");
const esc = (s: string) => s.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
const isSelected = (a: HeatmapAnnotation) => !!props.selected && props.selected.start === a.start && props.selected.end === a.end;

const fontStack = (name?: string | null) => {
  if (!name) return undefined;
  if (/times|georgia|cambria|garamond|serif/i.test(name)) return `"${name}", "Times New Roman", Times, Georgia, serif`;
  if (/consolas|courier|mono/i.test(name)) return `"${name}", ui-monospace, monospace`;
  return `"${name}", Arial, Helvetica, sans-serif`;
};

const paraStyle = computed<CSSProperties>(() => {
  const s = props.block.style;
  if (!s) return {};
  return {
    fontFamily: fontStack(s.fontFamily), fontSize: s.fontSizePt != null ? `${s.fontSizePt}pt` : undefined,
    fontWeight: s.fontWeight || undefined, fontStyle: s.fontStyle || undefined, color: s.color || undefined,
    textAlign: s.textAlign || undefined, lineHeight: s.lineHeight != null ? String(s.lineHeight) : undefined,
    marginLeft: s.marginLeftPt != null ? `${s.marginLeftPt}pt` : undefined, marginRight: s.marginRightPt != null ? `${s.marginRightPt}pt` : undefined,
    textIndent: s.textIndentPt != null ? `${s.textIndentPt}pt` : undefined,
    marginTop: s.marginTopPt != null ? `${s.marginTopPt}pt` : undefined, marginBottom: s.marginBottomPt != null ? `${s.marginBottomPt}pt` : undefined,
    borderTop: s.borderTop || undefined, borderBottom: s.borderBottom || undefined, paddingTop: s.borderTop ? "8px" : undefined,
  };
});

const imgAlign = computed(() => (props.block.style?.textAlign === "center" || !props.block.text ? "mx-auto" : props.block.style?.textAlign === "right" ? "ml-auto" : ""));

const segments = computed(() => {
  const txt = props.block.text || "";
  if (!txt) return [] as { text: string; anno?: HeatmapAnnotation }[];
  const hits: { start: number; end: number; anno: HeatmapAnnotation }[] = [];
  for (const a of props.block.annotations || []) {
    const snip = (a.text_snippet || "").trim();
    if (!snip) continue;
    let idx = txt.indexOf(snip), len = snip.length;
    if (idx < 0) {
      const m = new RegExp(snip.replace(/[.*+?^${}()|[\]\\]/g, "\\$&").replace(/\s+/g, "\\s+")).exec(txt);
      if (m) { idx = m.index; len = m[0].length; }
    }
    if (idx >= 0) hits.push({ start: idx, end: idx + len, anno: a });
  }
  hits.sort((x, y) => x.start - y.start || Number(props.isVisible(y.anno)) - Number(props.isVisible(x.anno)) || y.end - x.end);
  const out: { text: string; anno?: HeatmapAnnotation }[] = [];
  let pos = 0;
  for (const h of hits) {
    if (h.start < pos) continue;
    if (h.start > pos) out.push({ text: txt.slice(pos, h.start) });
    out.push({ text: txt.slice(h.start, h.end), anno: h.anno });
    pos = h.end;
  }
  if (pos < txt.length) out.push({ text: txt.slice(pos) });
  return out;
});

const tocSplit = computed(() => {
  const txt = props.block.text || "";
  if (!props.block.style?.hasTabLeader || !txt.includes("\t")) return null;
  const tabAt = txt.lastIndexOf("\t");
  const left: { text: string; anno?: HeatmapAnnotation }[] = [];
  let off = 0;
  for (const seg of segments.value) {
    if (off < tabAt) left.push({ text: seg.text.slice(0, Math.max(0, tabAt - off)), anno: seg.anno });
    off += seg.text.length;
  }
  return { left, right: txt.slice(tabAt + 1).trim() };
});

function enterEdit() {
  errMsg.value = "";
  if (tocSplit.value) {
    draftTocTitle.value = tocSplit.value.left.map((s) => s.text).join("").trim();
    draftTocPage.value = tocSplit.value.right;
  } else {
    const raw = (props.block.html || "").trim();
    draftHtml.value = raw ? (/^<(p|h[1-6]|div)\b/i.test(raw) ? raw : `<p>${raw}</p>`) : `<p>${esc(props.block.text || "")}</p>`;
  }
  editing.value = true;
}
const onDblClick = (e: MouseEvent) => { if (!(e.target as HTMLElement | null)?.closest("[data-ooxml-anno]")) enterEdit(); };
function extractSplits(html: string): string[] | undefined {
  const doc = new DOMParser().parseFromString(html, "text/html");
  const ps = Array.from(doc.body.querySelectorAll("p")).filter((p) => (p.textContent || "").trim()).map((p) => p.innerHTML.trim());
  return ps.length > 1 ? ps : undefined;
}
async function saveEdit() {
  if (saving.value) return;
  saving.value = true; errMsg.value = "";
  try {
    const payloadHtml = tocSplit.value ? `<p>${esc(draftTocTitle.value.trim())}\t${esc(draftTocPage.value.trim())}</p>` : draftHtml.value;
    const res = await reportBlocksService.patchBlock(props.reportId, props.block.block_id, payloadHtml, tocSplit.value ? undefined : extractSplits(payloadHtml));
    aiWarn.value = res.ai_warning ? (res.ai_reason || "Terdeteksi pola gaya penulisan AI pada suntingan ini.") : "";
    editing.value = false;
    emit("saved", { blockId: props.block.block_id, text: res.text, html: res.html, aiWarning: res.ai_warning, aiReason: res.ai_reason, newCompositeScore: res.new_composite_score });
  } catch (err: any) {
    errMsg.value = apiErrorMessage(err, "Perubahan ditolak karena masih terlalu mirip sumber rujukan.");
  } finally { saving.value = false; }
}
</script>

<template>
  <div class="group relative">
    <div v-if="!editing" class="relative" @dblclick="onDblClick">
      <button type="button" class="absolute -right-1 top-0 z-10 rounded-full border border-[#D5ECE8] bg-white px-2.5 py-0.5 text-[11px] font-medium text-[#0F766E] opacity-0 shadow-sm transition-opacity hover:bg-[#EBF8F6] group-hover:opacity-100 group-focus-within:opacity-100" @click="enterEdit">Sunting</button>
      <p v-if="block.text || block.style?.listPrefix || block.style?.borderTop || block.style?.borderBottom" :style="paraStyle" class="break-words text-[#14111C]" :class="tocSplit ? 'flex items-baseline gap-2' : 'whitespace-pre-line'">
        <span v-if="block.style?.listPrefix" class="mr-1 select-none">{{ block.style.listPrefix }}</span>
        <span :class="tocSplit ? '' : 'contents'">
          <template v-for="(seg, idx) in (tocSplit ? tocSplit.left : segments)" :key="idx">
            <span v-if="seg.anno && isVisible(seg.anno)" data-ooxml-anno="1" role="button" tabindex="0" class="cursor-pointer rounded-[3px] px-[1px] py-[1px] transition-all box-decoration-clone hover:brightness-95 focus:outline-none focus-visible:ring-2 focus-visible:ring-[#0F766E]" :class="[activeBgOf(seg.anno), isSelected(seg.anno) ? 'ring-2 ring-[#14111C]' : '']" @click.stop="emit('select', seg.anno)" @keydown.enter.prevent="emit('select', seg.anno)" @keydown.space.prevent="emit('select', seg.anno)">{{ seg.text }}</span>
            <span v-else>{{ seg.text }}</span>
          </template>
        </span>
        <span v-if="tocSplit" class="min-w-[12px] flex-1 border-b border-dotted border-[#94A3B8]" aria-hidden="true" />
        <span v-if="tocSplit" class="shrink-0 tabular-nums">{{ tocSplit.right }}</span>
      </p>
      <span v-if="aiWarn" class="mt-1 inline-block rounded-full border border-[#FDE68A] bg-[#FEF9C3] px-2.5 py-0.5 text-[11px] font-medium text-[#92400E]">Peringatan AI: {{ aiWarn }}</span>
    </div>
    <div v-else class="my-2 rounded-2xl border border-[#D5ECE8] bg-[#FAFCFB] p-3">
      <div v-if="tocSplit" class="flex flex-wrap items-end gap-2">
        <label class="min-w-[180px] flex-1 text-[11px] font-medium text-[#5E5A6B]">Judul Daftar Isi<input v-model="draftTocTitle" type="text" class="mt-1 w-full rounded-xl border border-[#D5ECE8] bg-white px-3 py-1.5 text-[13px] text-[#14111C] focus:border-[#0F766E] focus:outline-none" @keydown.enter.prevent="saveEdit" /></label>
        <label class="w-24 text-[11px] font-medium text-[#5E5A6B]">Hal.<input v-model="draftTocPage" type="text" class="mt-1 w-full rounded-xl border border-[#D5ECE8] bg-white px-3 py-1.5 text-right text-[13px] tabular-nums text-[#14111C] focus:border-[#0F766E] focus:outline-none" @keydown.enter.prevent="saveEdit" /></label>
      </div>
      <RichTextEditor v-else v-model="draftHtml" :compact="true" min-height="80px" />
      <Transition name="vt-mac-alert"><p v-if="errMsg" role="alert" class="mt-2 rounded-xl border border-[#FECACA] bg-[#FEF2F2] px-3 py-2 text-[12.5px] text-[#991B1B]">{{ errMsg }}</p></Transition>
      <div class="mt-2.5 flex flex-wrap items-center gap-2">
        <button type="button" :disabled="saving" class="vt-btn-dark rounded-lg px-4 py-1.5 text-[12px] font-semibold disabled:opacity-50" @click="saveEdit">{{ saving ? "Memeriksa..." : "Simpan & Periksa" }}</button>
        <button type="button" :disabled="saving" class="vt-btn-light rounded-lg px-3.5 py-1.5 text-[12px] font-medium disabled:opacity-50" @click="emit('reset', block.block_id); editing = false">Kembalikan asli</button>
        <button type="button" :disabled="saving" class="rounded-full px-3 py-1.5 text-[12px] font-medium text-[#5E5A6B] hover:text-[#14111C]" @click="editing = false; errMsg = ''">Batal</button>
      </div>
    </div>
    <img v-for="(img, ii) in block.images || []" :key="ii" :src="img.src" :width="img.widthPx || undefined" :height="img.heightPx || undefined" alt="Gambar naskah" class="pointer-events-none my-2 block h-auto max-w-full select-none rounded" :class="imgAlign" />
  </div>
</template>
