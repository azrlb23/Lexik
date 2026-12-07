<script setup lang="ts">
import { computed } from "vue";
import type { HeatmapAnnotation } from "../../types";
import { extractMediaAttachments, type MediaAttachment } from "../../utils/htmlMediaAnchors";

export interface PaperSlice {
  text: string;
  anno?: HeatmapAnnotation;
}

export interface PaperParagraph {
  slices: PaperSlice[];
  len: number;
  hasActive: boolean;
}

const props = defineProps<{
  paragraphs: PaperParagraph[];
  hasText: boolean;
  page: number;
  totalPages: number;
  selected?: HeatmapAnnotation | null;
  activeBgOf: (a: HeatmapAnnotation) => string;
  documentHtml?: string | null;
  mediaAttachments?: MediaAttachment[];
  fullText?: string | null;
}>();

const emit = defineEmits<{ (e: "select", a: HeatmapAnnotation): void }>();

const cleanFlow = (t: string) => t.replace(/\r?\n+/g, " ");
const norm = (t: string) => t.replace(/\s+/g, " ").trim();
const plainTextOf = (p: PaperParagraph) => cleanFlow(p.slices.map((s) => s.text).join("")).trim();

function isHeadingPara(p: PaperParagraph): boolean {
  if (p.hasActive) return false;
  const plain = plainTextOf(p);
  return plain.length > 0 && plain.length <= 90 && !/[.!?;:]$/.test(plain);
}

function paraClass(p: PaperParagraph): string {
  const align = plainTextOf(p).length > 90 ? "text-justify" : "text-left";
  return isHeadingPara(p) ? `${align} pt-2 font-semibold text-[15.5px] text-[#14111C]` : align;
}

const isSelected = (a: HeatmapAnnotation) =>
  !!props.selected && props.selected.start === a.start && props.selected.end === a.end;

const attachments = computed(() => props.mediaAttachments ?? extractMediaAttachments(props.documentHtml));

const mediaLayout = computed(() => {
  const leading: MediaAttachment[] = [];
  const byPara: Record<number, MediaAttachment[]> = {};
  const trailing: MediaAttachment[] = [];
  const list = attachments.value;
  if (!list.length) return { leading, byPara, trailing };

  const paraTexts = props.paragraphs.map((p) => norm(plainTextOf(p)));
  const fullNorm = props.fullText ? norm(props.fullText) : "";

  for (const att of list) {
    if (!att.anchor) {
      if (props.page === 1) leading.push(att);
      continue;
    }
    let idx = paraTexts.findIndex((t) => t.endsWith(att.anchor) || t.includes(att.anchor));
    if (idx < 0 && att.anchor.length >= 24) {
      idx = paraTexts.findIndex((t) => t.length >= 20 && att.anchor.endsWith(t));
    }
    if (idx >= 0) (byPara[idx] ??= []).push(att);
    else if (props.page === 1 && (!fullNorm || !fullNorm.includes(att.anchor))) trailing.push(att);
  }
  return { leading, byPara, trailing };
});
</script>

<template>
  <div class="rounded-[24px] border border-[#E8ECEB] bg-[#EEF2F1] p-4 sm:p-8">
    <article
      class="mx-auto max-w-[794px] rounded-[6px] border border-[#DCE3E1] bg-white px-6 py-8 shadow-[0_6px_24px_rgba(20,17,28,0.08)] sm:px-14 sm:py-12"
      aria-label="Lembar pratinjau naskah"
    >
      <header class="mb-6 flex items-center justify-between border-b border-[#F1F5F9] pb-3 text-[11.5px] text-[#6B7280]">
        <span>Pratinjau Lembar Naskah</span>
        <span class="tabular-nums">Halaman {{ page }} / {{ Math.max(1, totalPages) }}</span>
      </header>

      <p v-if="!hasText" class="py-20 text-center text-[15px] text-[#4B4757]">
        Teks naskah tidak tersedia untuk ditampilkan.
      </p>
      <p v-else-if="!paragraphs.length" class="py-20 text-center text-[15px] text-[#4B4757]">
        Tidak ada bagian tersorot pada saringan aktif.
      </p>

      <div v-else class="space-y-3 text-[15px] leading-[1.82] tracking-[-0.005em] text-[#14111C]">
        <div v-for="(att, li) in mediaLayout.leading" :key="`lead-${li}`" class="paper-media overflow-x-auto" v-html="att.html" />
        <template v-for="(p, pi) in paragraphs" :key="`${page}-${pi}`">
          <p :class="paraClass(p)">
            <template v-for="(s, si) in p.slices" :key="si">
              <span
                v-if="s.anno"
                :data-anno-start="s.anno.start"
                role="button"
                tabindex="0"
                class="cursor-pointer rounded-[3px] px-[1px] py-[1px] transition-all box-decoration-clone hover:brightness-95 focus:outline-none focus-visible:ring-2 focus-visible:ring-[#0F766E]"
                :class="[activeBgOf(s.anno), isSelected(s.anno) ? 'ring-2 ring-[#14111C]' : '']"
                @click="emit('select', s.anno)"
                @keydown.enter.prevent="emit('select', s.anno)"
                @keydown.space.prevent="emit('select', s.anno)"
              >{{ cleanFlow(s.text) }}</span>
              <span v-else>{{ cleanFlow(s.text) }}</span>
            </template>
          </p>
          <div v-for="(att, ai) in mediaLayout.byPara[pi] || []" :key="`${page}-${pi}-m-${ai}`" class="paper-media overflow-x-auto" v-html="att.html" />
        </template>
        <div v-for="(att, ti) in mediaLayout.trailing" :key="`trail-${ti}`" class="paper-media overflow-x-auto" v-html="att.html" />
      </div>

      <footer class="mt-10 border-t border-[#F1F5F9] pt-3 text-center text-[11.5px] tabular-nums text-[#6B7280]">
        Halaman {{ page }} dari {{ Math.max(1, totalPages) }}
      </footer>
    </article>
  </div>
</template>

<style scoped>
.paper-media :deep(table) { width: 100%; border-collapse: collapse; margin: 0.75rem 0; font-size: 13.5px; }
.paper-media :deep(th),
.paper-media :deep(td) { border: 1px solid #cbd5e1; padding: 0.45rem 0.65rem; text-align: left; vertical-align: top; }
.paper-media :deep(th) { background: #f8fafc; font-weight: 600; }
.paper-media :deep(img) { max-width: 100%; height: auto; border-radius: 0.375rem; margin: 0.75rem auto; display: block; }
</style>
