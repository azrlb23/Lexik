<script setup lang="ts">
import { computed, ref, watch } from "vue";
import RichTextEditor from "./RichTextEditor.vue";
import { auditService } from "../../services/auditService";
import { apiErrorMessage } from "../../utils/errorMessage";
import { plainTextToHtml } from "../../utils/htmlFormat";
import { htmlToText, joinPagesHtml, splitHtmlIntoPages } from "../../utils/htmlPagination";

const props = defineProps<{
  reportId: string;
  initialHtml?: string | null;
  fallbackText?: string | null;
}>();

const emit = defineEmits<{
  (e: "saved", payload: { html: string; plainText: string; aiWarning: boolean; aiReason?: string | null }): void;
}>();

const pages = ref<string[]>(["<p></p>"]);
const page = ref(1);
const dirtyPages = ref<Set<number>>(new Set());
const lastSavedHtml = ref("");
const saving = ref(false);
const error = ref("");
const status = ref<{ plagiarismPassed: boolean; aiWarning: boolean; aiReason?: string | null } | null>(null);

const safePage = computed(() => Math.min(Math.max(1, page.value), Math.max(1, pages.value.length)));

const currentPageHtml = computed({
  get: () => pages.value[safePage.value - 1] ?? "<p></p>",
  set: (v: string) => {
    const idx = safePage.value - 1;
    pages.value[idx] = v;
    dirtyPages.value.add(idx);
  },
});

watch(
  [() => props.reportId, () => props.initialHtml, () => props.fallbackText],
  ([newId], oldVals) => {
    if (oldVals && newId !== oldVals[0]) lastSavedHtml.value = "";
    if (props.initialHtml && props.initialHtml === lastSavedHtml.value) return;
    const seed = props.initialHtml?.trim() ? props.initialHtml : plainTextToHtml(props.fallbackText || "");
    pages.value = splitHtmlIntoPages(seed);
    page.value = 1;
    dirtyPages.value.clear();
    status.value = null;
    error.value = "";
  },
  { immediate: true }
);

async function save() {
  if (!props.reportId || saving.value) return;
  const fullHtml = joinPagesHtml(pages.value);
  const fullPlain = htmlToText(fullHtml);
  if (!fullPlain.trim() || fullPlain.trim().length < 3) {
    error.value = "Naskah tidak boleh kosong.";
    return;
  }
  saving.value = true;
  error.value = "";
  const changedText = [...dirtyPages.value]
    .sort((a, b) => a - b)
    .map((i) => htmlToText(pages.value[i] || ""))
    .filter(Boolean)
    .join("\n\n")
    .slice(0, 10000);
  try {
    const res = await auditService.saveDocumentContent(props.reportId, fullHtml, changedText || undefined);
    lastSavedHtml.value = res.html;
    dirtyPages.value.clear();
    status.value = {
      plagiarismPassed: res.plagiarism_passed,
      aiWarning: res.ai_warning,
      aiReason: res.ai_reason,
    };
    emit("saved", {
      html: res.html,
      plainText: fullPlain,
      aiWarning: res.ai_warning,
      aiReason: res.ai_reason,
    });
  } catch (err: any) {
    error.value = apiErrorMessage(err, "Periksa ulang gagal. Naskah masih terlalu mirip sumber rujukan.");
  } finally {
    saving.value = false;
  }
}
</script>

<template>
  <div class="mt-2">
    <div class="mb-3 flex flex-wrap items-center justify-between gap-2 rounded-2xl border border-[#E8ECEB] bg-[#FAFCFB] px-3.5 py-2">
      <div class="flex items-center gap-2">
        <button
          type="button"
          :disabled="safePage <= 1"
          class="inline-flex h-8 cursor-pointer items-center rounded-full border border-[#DCE3E1] bg-white px-3.5 text-[12.5px] font-medium text-[#14111C] transition-colors hover:bg-[#F3F6F5] disabled:cursor-not-allowed disabled:opacity-40"
          @click="page = safePage - 1"
        >
          Sebelumnya
        </button>
        <span class="px-1.5 text-[13px] font-medium text-[#14111C]">Halaman {{ safePage }} dari {{ pages.length }}</span>
        <button
          type="button"
          :disabled="safePage >= pages.length"
          class="inline-flex h-8 cursor-pointer items-center rounded-full border border-[#DCE3E1] bg-white px-3.5 text-[12.5px] font-medium text-[#14111C] transition-colors hover:bg-[#F3F6F5] disabled:cursor-not-allowed disabled:opacity-40"
          @click="page = safePage + 1"
        >
          Berikutnya
        </button>
      </div>
      <span v-if="dirtyPages.size > 0" class="inline-flex items-center rounded-full bg-[#FEF9C3] px-3 py-1 text-[12px] font-medium text-[#92400E]">
        Perubahan belum disimpan
      </span>
    </div>

    <RichTextEditor v-model="currentPageHtml" :paper-mode="true" min-height="560px" aria-label="Editor naskah lengkap" />

    <Transition name="vt-mac-alert">
      <p v-if="error" role="alert" class="mt-3 text-[13.5px] font-medium text-[#B91C1C]">{{ error }}</p>
    </Transition>

    <div class="mt-4 flex flex-wrap items-center justify-between gap-3 border-t border-[#E8ECEB] pt-4">
      <div class="flex flex-wrap items-center gap-3">
        <template v-if="status">
          <span v-if="status.plagiarismPassed" class="inline-flex items-center gap-1.5 text-[13px] font-semibold text-[#047857]"><span class="h-1.5 w-1.5 rounded-full bg-[#16A34A]" aria-hidden="true" />Lulus Plagiarisme</span>
          <span v-if="!status.aiWarning" class="inline-flex items-center gap-1.5 text-[13px] font-semibold text-[#047857]"><span class="h-1.5 w-1.5 rounded-full bg-[#16A34A]" aria-hidden="true" />Bebas Pola AI</span>
          <span v-else class="inline-flex items-center rounded-full bg-[#FEF9C3] px-3.5 py-1.5 text-[13px] font-semibold text-[#92400E]">Peringatan Pola AI</span>
          <span v-if="status.aiWarning && status.aiReason" class="text-[13px] text-[#92400E]">{{ status.aiReason }}</span>
        </template>
        <span v-else class="text-[13px] text-[#5E5A6B]">Sunting naskah lengkap lalu simpan dengan periksa ulang gratis (0 token).</span>
      </div>
      <button type="button" :disabled="saving" class="vt-btn-dark inline-flex h-9 cursor-pointer items-center rounded-lg px-4 text-[13.5px] font-semibold disabled:cursor-not-allowed disabled:opacity-40 focus:outline-none focus-visible:ring-2 focus-visible:ring-[#0F766E]" @click="save">
        {{ saving ? "Memeriksa ulang..." : "Periksa Ulang & Simpan" }}
      </button>
    </div>
  </div>
</template>
