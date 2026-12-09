<script setup lang="ts">
import { computed, onUnmounted, ref, watch } from "vue";
import { useRouter } from "vue-router";
import type { HeatmapAnnotation } from "../../types";
import { useParaphraseState } from "../../composables/useParaphraseState";
import { plainTextToHtml } from "../../utils/htmlFormat";
import { useAuthStore } from "../../stores/auth";
import RichTextEditor from "./RichTextEditor.vue";

const router = useRouter();
const authStore = useAuthStore();
const { getEntry, runGenerate, runApply } = useParaphraseState();
const trialRemaining = computed(() => authStore.user?.ai_trial_remaining ?? 0);
const needsUpgrade = computed(() => authStore.role === "FREE" && trialRemaining.value <= 0);
const props = defineProps<{ reportId?: string; selected?: HeatmapAnnotation | null; showManual?: boolean }>();
const emit = defineEmits<{ (e: "applied", d: { appliedText: string; newCompositeScore?: number }): void; (e: "update:showManual", v: boolean): void }>();

const cacheKey = (sel?: HeatmapAnnotation | null) => (sel?.sentence_id ? `${sel.sentence_id}:SENTENCE` : "");
const key = computed(() => cacheKey(props.selected));
const state = computed(() => getEntry(key.value || "__empty__"));
const applying = computed(() => state.value.applyingId !== null);
const copiedId = ref<string | number | null>(null), localManual = ref(false), manualText = ref(""), manualHtml = ref("");
const manualOpen = computed({ get: () => props.showManual ?? localManual.value, set: (v: boolean) => { localManual.value = v; emit("update:showManual", v); } });
let copyTimer: ReturnType<typeof setTimeout> | null = null;

function seedManual() {
  const raw = props.selected?.text_snippet || "";
  manualText.value = raw;
  manualHtml.value = plainTextToHtml(raw);
}
watch(manualOpen, (open) => { if (open) seedManual(); });
watch(() => [props.selected?.sentence_id, props.selected?.text_snippet], () => {
  manualOpen.value = false;
  seedManual();
}, { immediate: true });

async function copyVariation(id: string | number, text: string) {
  try {
    await navigator.clipboard.writeText(text);
    copiedId.value = id;
    if (copyTimer) clearTimeout(copyTimer);
    copyTimer = setTimeout(() => { copiedId.value = null; }, 1800);
  } catch { state.value.error = "Gagal menyalin teks ke clipboard."; }
}
async function generate() {
  if (needsUpgrade.value) return router.push("/billing");
  const sid = props.selected?.sentence_id;
  if (!sid || !key.value) return;
  await runGenerate(sid, key.value, () => void authStore.fetchProfile());
}
async function apply(text: string, selectedHtml?: string, optionId: string | number = "manual") {
  const sid = props.selected?.sentence_id;
  if (!sid || !key.value) return;
  const res = await runApply(sid, key.value, text, selectedHtml, optionId);
  if (res) {
    emit("applied", res);
    manualOpen.value = false;
  }
}
const scoreTone = (s?: number) => ((s ?? 0) >= 80 ? "text-[#B91C1C]" : (s ?? 0) >= 55 ? "text-[#B45309]" : "text-[#047857]");
onUnmounted(() => { if (copyTimer) clearTimeout(copyTimer); });
</script>

<template>
  <div class="flex flex-col">
    <p v-if="!selected" class="py-10 text-center text-[15px] text-[#5E5A6B]">Pilih kalimat yang tersorot di naskah, lalu minta bantuan parafrase.</p>
    <template v-else>
      <div v-if="manualOpen" class="mb-3 rounded-xl border border-black/[0.08] bg-white p-3.5">
        <p class="mb-2 text-[12px] font-semibold text-[#101820]">Sunting manual</p>
        <RichTextEditor v-model="manualHtml" :compact="true" min-height="120px" aria-label="Sunting teks secara manual" @update:plain-text="manualText = $event" />
        <button type="button" :disabled="applying || !manualText.trim()" class="vt-btn-dark mt-2.5 ml-auto flex h-8 cursor-pointer items-center rounded-lg px-4 text-[12.5px] font-semibold disabled:opacity-40" @click="apply(manualText, manualHtml, 'manual')">{{ state.applyingId === 'manual' ? "Memeriksa sumber..." : "Pakai teks ini" }}</button>
      </div>

      <Transition name="vt-mac-alert">
        <div v-if="state.recheckStatus" class="mb-3 flex flex-wrap items-center gap-3 text-[12.5px] font-semibold">
          <span v-if="state.recheckStatus.plagiarismPassed" class="inline-flex items-center gap-1.5 text-[#047857]"><span class="h-1.5 w-1.5 rounded-full bg-[#16A34A]" aria-hidden="true" />Lulus Plagiarisme</span>
          <span v-if="!state.recheckStatus.aiWarning" class="inline-flex items-center gap-1.5 text-[#047857]"><span class="h-1.5 w-1.5 rounded-full bg-[#16A34A]" aria-hidden="true" />Bebas Pola AI</span>
          <span v-else class="text-[#92400E]">Peringatan Pola AI{{ state.recheckStatus.aiReason ? `: ${state.recheckStatus.aiReason}` : "" }}</span>
        </div>
      </Transition>
      <Transition name="vt-mac-alert">
        <p v-if="state.error" class="mb-3 text-[14px] font-medium text-[#B91C1C]" role="alert">{{ state.error }}</p>
      </Transition>

      <ul v-if="state.variations.length" class="divide-y divide-black/[0.06]">
        <li v-for="v in state.variations" :key="v.option_id" class="py-3.5 first:pt-0 last:pb-2">
          <div class="flex items-center justify-between gap-2 text-[11.5px] text-[#5E5A6B]">
            <span class="font-semibold text-[#101820]">{{ v.style }}</span>
            <span class="font-semibold tabular-nums" :class="scoreTone(v.predicted_score)">{{ (v.predicted_score ?? 0).toFixed(1).replace(".", ",") }}%</span>
          </div>
          <p class="mt-1.5 text-[13.5px] leading-relaxed text-[#14111C]">{{ v.text }}</p>
          <p v-if="v.similar_to_source" class="mt-1.5 text-[12px] font-medium text-[#B45309]">Mirip sumber ({{ Math.round(v.source_overlap_pct ?? 0) }}%).</p>
          <div class="mt-2.5 flex items-center justify-end gap-1.5">
            <button type="button" class="inline-flex h-7 cursor-pointer items-center rounded-lg px-2.5 text-[12px] font-medium text-[#354B60] hover:bg-black/[0.04] hover:text-[#101820]" @click="copyVariation(v.option_id, v.text)">{{ copiedId === v.option_id ? "Tersalin" : "Salin" }}</button>
            <button type="button" :disabled="applying || v.similar_to_source" class="vt-btn-dark inline-flex h-7 cursor-pointer items-center rounded-lg px-3 text-[12px] font-semibold disabled:opacity-40" @click="apply(v.text, undefined, v.option_id)">{{ state.applyingId === v.option_id ? "Memproses..." : "Pakai" }}</button>
          </div>
        </li>
      </ul>

      <div class="sticky -bottom-6 z-10 -mb-6 mt-3 border-t border-black/[0.06] bg-white pb-6 pt-3 sm:-bottom-8 sm:-mb-8 sm:pb-8">
        <button type="button" :disabled="needsUpgrade ? false : state.busy || !selected.sentence_id" class="vt-btn-dark inline-flex h-10 w-full cursor-pointer items-center justify-center rounded-lg px-4 text-[13px] font-semibold focus:outline-none focus-visible:ring-2 focus-visible:ring-[#0F766E] focus-visible:ring-offset-2 disabled:opacity-40" @click="generate">{{ needsUpgrade ? "Aktifkan Premium" : state.busy ? "Menulis ulang..." : authStore.role === "FREE" ? `Buat 3 pilihan kalimat (${trialRemaining}x)` : "Buat 3 pilihan kalimat" }}</button>
      </div>
    </template>
  </div>
</template>
