<script lang="ts">
import type { ParaphraseVariation } from "../../services/chatService";
const cache = new Map<string, ParaphraseVariation[]>();
</script>

<script setup lang="ts">
import { computed, onUnmounted, ref, watch } from "vue";
import { useRouter } from "vue-router";
import type { HeatmapAnnotation } from "../../types";
import { chatService } from "../../services/chatService";
import { friendlyChatError } from "../../utils/errorMessage";
import { plainTextToHtml } from "../../utils/htmlFormat";
import { useAuthStore } from "../../stores/auth";
import RichTextEditor from "./RichTextEditor.vue";

const router = useRouter();
const authStore = useAuthStore();
const trialRemaining = computed(() => authStore.user?.ai_trial_remaining ?? 0);
const needsUpgrade = computed(() => authStore.role === "FREE" && trialRemaining.value <= 0);
const props = defineProps<{ reportId?: string; selected?: HeatmapAnnotation | null; documentText?: string }>();
const emit = defineEmits<{ (e: "applied", d: { appliedText: string; newCompositeScore?: number }): void }>();

type Mode = "SENTENCE" | "PARAGRAPH";
const MODES: { key: Mode; label: string; cta: string }[] = [
  { key: "SENTENCE", label: "Kalimat", cta: "Buat 3 pilihan kalimat" },
  { key: "PARAGRAPH", label: "Paragraf", cta: "Buat 3 pilihan paragraf" },
];
const mode = ref<Mode>("SENTENCE");
const activeCta = computed(() => MODES.find((m) => m.key === mode.value)?.cta || "Buat 3 pilihan kalimat");
const busy = ref(false), applying = ref(false), error = ref("");
const variations = ref<ParaphraseVariation[]>([]);
const copiedId = ref<string | number | null>(null);
const showManual = ref(false), manualText = ref(""), manualHtml = ref("");
const recheckStatus = ref<{ plagiarismPassed: boolean; aiWarning: boolean; aiReason?: string | null } | null>(null);
let copyTimer: ReturnType<typeof setTimeout> | null = null;

const cacheKey = (sel?: HeatmapAnnotation | null, m: Mode = mode.value) =>
  sel?.sentence_id ? `${sel.sentence_id}:${m}:${sel.text_snippet}` : "";

function activeText(sel?: HeatmapAnnotation | null, m: Mode = mode.value) {
  const snip = sel?.text_snippet || "";
  if (m !== "PARAGRAPH" || !props.documentText || !sel) return snip;
  let pos = 0;
  for (const part of props.documentText.split("\n\n")) {
    const end = pos + part.length;
    if (sel.start >= pos && sel.start <= end) return part.trim() || snip;
    pos = end + 2;
  }
  return snip;
}
function seedManual() {
  const raw = activeText(props.selected, mode.value);
  manualText.value = raw;
  manualHtml.value = plainTextToHtml(raw);
}
function syncState() {
  const k = cacheKey(props.selected, mode.value);
  variations.value = k ? cache.get(k) || [] : [];
  seedManual();
}
function selectMode(m: Mode) { mode.value = m; error.value = ""; syncState(); }
function toggleManual() { showManual.value = !showManual.value; if (showManual.value) seedManual(); }
watch(() => props.selected?.sentence_id, () => { recheckStatus.value = null; });
watch(() => [props.selected?.sentence_id, props.selected?.text_snippet], () => {
  error.value = ""; showManual.value = false; syncState();
}, { immediate: true });

async function copyVariation(id: string | number, text: string) {
  try {
    await navigator.clipboard.writeText(text);
    copiedId.value = id;
    if (copyTimer) clearTimeout(copyTimer);
    copyTimer = setTimeout(() => { copiedId.value = null; }, 1800);
  } catch { error.value = "Gagal menyalin teks ke clipboard."; }
}
async function generate() {
  if (needsUpgrade.value) return router.push("/billing");
  if (!props.selected?.sentence_id) return;
  const k = cacheKey(props.selected, mode.value);
  const hit = k ? cache.get(k) : undefined;
  if (hit?.length) { variations.value = hit; return; }
  busy.value = true; error.value = ""; variations.value = [];
  try {
    const res = (await chatService.paraphrase(props.selected.sentence_id, mode.value)).variations;
    if (k && res.length) cache.set(k, res);
    variations.value = res;
    void authStore.fetchProfile();
  } catch (err: any) { error.value = friendlyChatError(err); }
  finally { busy.value = false; }
}
async function apply(text: string, selectedHtml?: string) {
  if (!props.selected?.sentence_id || !text.trim()) return;
  applying.value = true; error.value = ""; recheckStatus.value = null;
  try {
    const res = await chatService.applyParaphrase(props.selected.sentence_id, text, mode.value, selectedHtml);
    const k = cacheKey(props.selected, mode.value);
    if (k) cache.delete(k);
    recheckStatus.value = { plagiarismPassed: res.plagiarism_passed ?? true, aiWarning: res.ai_warning ?? false, aiReason: res.ai_reason };
    emit("applied", { appliedText: res.current_text || text, newCompositeScore: res.new_composite_score });
    variations.value = []; showManual.value = false;
  } catch (err: any) { error.value = friendlyChatError(err); }
  finally { applying.value = false; }
}
const scoreTone = (s?: number) => ((s ?? 0) >= 80 ? "text-[#B91C1C]" : (s ?? 0) >= 55 ? "text-[#B45309]" : "text-[#047857]");
onUnmounted(() => { if (copyTimer) clearTimeout(copyTimer); });
</script>

<template>
  <div>
    <div class="grid grid-cols-2 gap-1 rounded-full bg-[#F4F5F6] p-1" role="tablist" aria-label="Cakupan tulis ulang">
      <button v-for="m in MODES" :key="m.key" type="button" role="tab" :aria-selected="mode === m.key" class="inline-flex h-9 cursor-pointer items-center justify-center rounded-lg text-[13.5px] font-medium transition-all focus:outline-none focus-visible:ring-2 focus-visible:ring-[#0F766E]" :class="mode === m.key ? 'bg-white text-[#14111C] shadow-lift' : 'text-[#5E5A6B] hover:text-[#14111C]'" @click="selectMode(m.key)">{{ m.label }}</button>
    </div>

    <p v-if="!selected" class="py-10 text-center text-[15px] text-[#5E5A6B]">Pilih kalimat yang tersorot di naskah, lalu minta bantuan parafrase.</p>
    <template v-else>
      <div class="mt-5 flex flex-col gap-2.5">
        <button type="button" :disabled="needsUpgrade ? false : busy || !selected.sentence_id" class="vt-btn-dark inline-flex h-10 w-full cursor-pointer items-center justify-center rounded-lg px-4 text-[13.5px] font-semibold focus:outline-none focus-visible:ring-2 focus-visible:ring-[#0F766E] focus-visible:ring-offset-2 disabled:opacity-40" @click="generate">{{ needsUpgrade ? "Aktifkan Premium untuk Tulis Ulang" : busy ? "Menulis ulang..." : authStore.role === "FREE" ? `${activeCta} (${trialRemaining}x trial)` : activeCta }}</button>
        <button type="button" :aria-expanded="showManual" class="vt-btn-light ml-auto inline-flex h-9 cursor-pointer items-center rounded-lg px-4 text-[13px] font-semibold text-[#14111C] focus:outline-none focus-visible:ring-2 focus-visible:ring-[#0F766E]" @click="toggleManual">{{ showManual ? "Tutup edit" : "Edit sendiri" }}</button>
      </div>
      <div v-if="showManual" class="mt-3 rounded-[20px] border border-[#CBE6E1] bg-white p-4">
        <p class="mb-2 text-[12.5px] font-semibold text-[#0F766E]">Sunting teks secara manual</p>
        <RichTextEditor v-model="manualHtml" :compact="true" min-height="130px" aria-label="Sunting teks secara manual" @update:plain-text="manualText = $event" />
        <button type="button" :disabled="applying || !manualText.trim()" class="vt-btn-dark mt-3 ml-auto flex h-10 cursor-pointer items-center rounded-lg px-5 text-[13.5px] font-semibold focus:outline-none focus-visible:ring-2 focus-visible:ring-[#0F766E] disabled:opacity-40" @click="apply(manualText, manualHtml)">{{ applying ? "Memeriksa sumber..." : "Pakai teks ini" }}</button>
      </div>
    </template>
    <div v-if="recheckStatus" class="mt-3 flex flex-wrap items-center gap-2 text-[12.5px] font-semibold">
      <span v-if="recheckStatus.plagiarismPassed" class="rounded-full bg-[#EBF8F6] px-3 py-1 text-[#0F766E]">Lulus Plagiarisme</span>
      <span v-if="!recheckStatus.aiWarning" class="rounded-full bg-[#EBF8F6] px-3 py-1 text-[#0F766E]">Bebas Pola AI</span>
      <span v-else class="rounded-full bg-[#FEF9C3] px-3 py-1 text-[#92400E]">Peringatan Pola AI{{ recheckStatus.aiReason ? `: ${recheckStatus.aiReason}` : "" }}</span>
    </div>
    <p v-if="error" class="mt-3 text-[14px] font-medium text-[#B91C1C]" role="alert">{{ error }}</p>

    <div v-if="variations.length" class="mt-4 grid grid-cols-1 gap-3 sm:grid-cols-2 sm:items-start">
      <div class="rounded-xl border border-black/[0.06] bg-[#FAFAFB] p-3.5 sm:sticky sm:top-2">
        <p class="text-[11px] font-semibold uppercase tracking-wide text-[#7394AC]">Teks saat ini</p>
        <p class="mt-1.5 text-[13px] leading-relaxed text-[#354B60]">{{ activeText(selected, mode) }}</p>
      </div>
      <ul class="space-y-2.5">
        <li v-for="v in variations" :key="v.option_id" class="rounded-xl border border-black/[0.08] bg-white p-3.5">
          <div class="flex items-center justify-between gap-2 text-[11.5px] text-[#5E5A6B]">
            <span class="font-semibold text-[#101820]">{{ v.style }}</span>
            <span class="font-semibold tabular-nums" :class="scoreTone(v.predicted_score)">{{ (v.predicted_score ?? 0).toFixed(1).replace(".", ",") }}%</span>
          </div>
          <p class="mt-1.5 text-[13.5px] leading-relaxed text-[#14111C]">{{ v.text }}</p>
          <p v-if="v.similar_to_source" class="mt-1.5 text-[12px] font-medium text-[#B45309]">Mirip sumber ({{ Math.round(v.source_overlap_pct ?? 0) }}%).</p>
          <div class="mt-2.5 flex items-center justify-end gap-1.5">
            <button type="button" class="inline-flex h-8 cursor-pointer items-center rounded-lg border border-black/[0.08] bg-white px-3 text-[12px] font-medium text-[#14111C] hover:border-black/[0.2]" @click="copyVariation(v.option_id, v.text)">{{ copiedId === v.option_id ? "Tersalin" : "Salin" }}</button>
            <button type="button" :disabled="applying || v.similar_to_source" class="vt-btn-dark inline-flex h-8 cursor-pointer items-center rounded-lg px-3.5 text-[12px] font-semibold disabled:opacity-40" @click="apply(v.text)">{{ applying ? "Memproses..." : "Pakai" }}</button>
          </div>
        </li>
      </ul>
    </div>
  </div>
</template>
