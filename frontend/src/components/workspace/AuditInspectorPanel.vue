<script setup lang="ts">
import { computed, ref, watch } from "vue";
import type { HeatmapAnnotation } from "../../types";
import DrawerDetails from "./DrawerDetails.vue";
import ParaphrasePanel from "./ParaphrasePanel.vue";

const props = defineProps<{
  reportId: string;
  selected: HeatmapAnnotation | null;
  annotations: HeatmapAnnotation[];
  documentText?: string;
  showClose?: boolean;
}>();

const emit = defineEmits<{
  (e: "select", a: HeatmapAnnotation): void;
  (e: "close"): void;
  (e: "preview-source", p: { title?: string; corpus_doc_id?: string; source_url?: string }): void;
  (e: "applied", ev: { appliedText: string; newCompositeScore?: number }): void;
}>();

const currentIndex = computed(() => {
  const sel = props.selected;
  if (!sel || !props.annotations.length) return -1;
  const bySpanAndId = props.annotations.findIndex(
    (a) => a.start === sel.start && a.end === sel.end && (!sel.sentence_id || a.sentence_id === sel.sentence_id)
  );
  if (bySpanAndId >= 0) return bySpanAndId;
  const bySpan = props.annotations.findIndex((a) => a.start === sel.start && a.end === sel.end);
  if (bySpan >= 0) return bySpan;
  return sel.sentence_id ? props.annotations.findIndex((a) => a.sentence_id === sel.sentence_id) : -1;
});

const showManual = ref(false);
watch(() => props.selected?.sentence_id, () => { showManual.value = false; });

function step(delta: number) {
  const len = props.annotations.length;
  if (!len) return;
  const idx = currentIndex.value;
  const nextIdx = idx < 0 ? (delta > 0 ? 0 : len - 1) : (idx + delta + len) % len;
  emit("select", props.annotations[nextIdx]);
}
</script>

<template>
  <div class="flex flex-col">
    <div class="flex items-center justify-between gap-3 border-b border-[#E8ECEB] pb-4">
      <div class="flex items-center gap-1.5">
        <h2 class="text-[19px] font-semibold tracking-[-0.02em] text-[#14111C]">Detail &amp; Tulis ulang</h2>
        <button
          v-if="selected"
          type="button"
          aria-label="Edit sendiri"
          title="Edit sendiri"
          :aria-pressed="showManual"
          class="inline-flex h-8 w-8 cursor-pointer items-center justify-center rounded-full transition-colors hover:bg-black/[0.04] hover:text-[#101820] focus:outline-none focus-visible:ring-2 focus-visible:ring-[#354B60]"
          :class="showManual ? 'bg-black/[0.06] text-[#101820]' : 'text-[#354B60]'"
          @click="showManual = !showManual"
        >
          <svg class="h-4 w-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
            <path d="M12 20h9" /><path d="M16.5 3.5a2.121 2.121 0 1 1 3 3L7 19l-4 1 1-4L16.5 3.5z" />
          </svg>
        </button>
      </div>
      <div class="flex items-center gap-1">
        <template v-if="annotations.length > 0">
          <span class="mr-1 text-[13px] font-medium tabular-nums text-[#5E5A6B]">{{ currentIndex >= 0 ? currentIndex + 1 : 0 }} / {{ annotations.length }}</span>
          <button type="button" aria-label="Sorotan sebelumnya" title="Sorotan sebelumnya" class="inline-flex h-8 w-8 cursor-pointer items-center justify-center rounded-full text-[#354B60] transition-colors hover:bg-black/[0.04] hover:text-[#101820] focus:outline-none focus-visible:ring-2 focus-visible:ring-[#354B60]" @click="step(-1)">
            <svg class="h-4 w-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="m15 18-6-6 6-6" /></svg>
          </button>
          <button type="button" aria-label="Sorotan berikutnya" title="Sorotan berikutnya" class="inline-flex h-8 w-8 cursor-pointer items-center justify-center rounded-full text-[#354B60] transition-colors hover:bg-black/[0.04] hover:text-[#101820] focus:outline-none focus-visible:ring-2 focus-visible:ring-[#354B60]" @click="step(1)">
            <svg class="h-4 w-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="m9 18 6-6-6-6" /></svg>
          </button>
        </template>
        <button v-if="showClose" type="button" aria-label="Tutup" title="Tutup" class="inline-flex h-8 w-8 cursor-pointer items-center justify-center rounded-full text-[#354B60] transition-colors hover:bg-black/[0.04] hover:text-[#101820] focus:outline-none focus-visible:ring-2 focus-visible:ring-[#354B60]" @click="emit('close')">
          <svg class="h-4 w-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M18 6 6 18M6 6l12 12" /></svg>
        </button>
      </div>
    </div>

    <div v-if="!selected" class="py-10 text-center">
      <p class="text-[14.5px] leading-relaxed text-[#5E5A6B]">Pilih kalimat tersorot di naskah untuk melihat sumber pembanding atau menulis ulang.</p>
      <button v-if="annotations.length > 0" type="button" class="vt-btn-dark mt-5 inline-flex h-11 cursor-pointer items-center justify-center rounded-full px-6 text-[14px] font-semibold focus:outline-none focus-visible:ring-2 focus-visible:ring-[#0F766E]" @click="emit('select', annotations[0])">Pilih sorotan pertama</button>
    </div>

    <div v-else class="mt-5 grid grid-cols-1 gap-6 lg:grid-cols-12 lg:items-start">
      <div class="lg:col-span-6 lg:border-r lg:border-black/[0.06] lg:pr-6">
        <DrawerDetails :selected="selected" @preview-source="emit('preview-source', $event)" />
      </div>
      <div class="lg:col-span-6">
        <ParaphrasePanel v-model:show-manual="showManual" :report-id="reportId" :selected="selected" :document-text="documentText" @applied="emit('applied', $event)" />
      </div>
    </div>
  </div>
</template>
