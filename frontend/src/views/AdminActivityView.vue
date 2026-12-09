<script setup lang="ts">
import { onMounted, ref } from "vue";
import { useAdminData, useSectionReveal } from "../composables";
import { AuditLogTable } from "../components/admin";

const { sectionRef, isVisible } = useSectionReveal({ threshold: 0.06, rootMargin: "0px" });
const { loading, error, logs, logsMeta, fetchLogs } = useAdminData();

const selectedAction = ref("");
const selectedResult = ref<"" | "FAILED">("");
const page = ref(1);

function loadLogs() {
  void fetchLogs({ action_type: selectedAction.value, result: selectedResult.value, page: page.value });
}

function handleAction(action: string) {
  selectedAction.value = action;
  page.value = 1;
  loadLogs();
}

function handleResult(result: "" | "FAILED") {
  selectedResult.value = result;
  page.value = 1;
  loadLogs();
}

function handlePage(nextPage: number) {
  page.value = nextPage;
  loadLogs();
}

onMounted(loadLogs);
</script>

<template>
  <div ref="sectionRef" class="vt-section mx-auto max-w-[1360px] px-4 pb-24 pt-5 text-[#101820] sm:px-6 sm:pt-7" :class="{ 'is-visible': isVisible }">
    <Transition name="vt-mac-alert">
      <div v-if="error && !loading" class="mb-6 flex flex-col gap-3 rounded-xl border border-black/[0.06] bg-white p-6 shadow-[0_2px_12px_-4px_rgba(16,24,32,0.06)] sm:flex-row sm:items-center sm:justify-between" role="alert">
        <p class="text-[15px] font-medium text-[#B91C1C]">{{ error }}</p>
        <button type="button" class="inline-flex h-10 cursor-pointer items-center justify-center rounded-lg bg-[#101820] px-4 text-[13.5px] font-semibold text-white transition-colors hover:bg-[#27323F] focus:outline-none focus-visible:ring-2 focus-visible:ring-[#354B60]" @click="loadLogs">Coba lagi</button>
      </div>
    </Transition>

    <div class="vt-reveal vt-d-1">
      <AuditLogTable
        :logs="logs"
        :loading="loading"
        :page="logsMeta.page"
        :pages="logsMeta.pages"
        :total="logsMeta.total"
        :selected-action="selectedAction"
        :selected-result="selectedResult"
        @update:selected-action="handleAction"
        @update:selected-result="handleResult"
        @change-page="handlePage"
      >
        <template #actions>
          <button type="button" :disabled="loading" aria-label="Muat ulang" title="Muat ulang" class="inline-flex h-9 w-9 cursor-pointer items-center justify-center rounded-full text-[#354B60] transition-colors hover:text-[#101820] focus:outline-none focus-visible:ring-2 focus-visible:ring-[#354B60] disabled:cursor-not-allowed disabled:opacity-50" @click="loadLogs">
            <svg class="h-4 w-4" :class="{ 'animate-spin': loading }" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M21 12a9 9 0 1 1-9-9c2.52 0 4.93 1 6.74 2.74L21 8" /><path d="M21 3v5h-5" /></svg>
          </button>
        </template>
      </AuditLogTable>
    </div>
  </div>
</template>
