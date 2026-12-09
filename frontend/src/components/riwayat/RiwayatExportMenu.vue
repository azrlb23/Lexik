<script setup lang="ts">
import { onMounted, onUnmounted, ref } from "vue";

defineProps<{ disabled?: boolean }>();
const emit = defineEmits<{ (e: "exportPdf"): void; (e: "exportXlsx"): void }>();

const open = ref(false);
const rootRef = ref<HTMLElement | null>(null);

function pick(fmt: "pdf" | "xlsx") {
  open.value = false;
  if (fmt === "pdf") emit("exportPdf");
  else emit("exportXlsx");
}
function onPointerDown(e: PointerEvent) {
  if (open.value && rootRef.value && !rootRef.value.contains(e.target as Node)) open.value = false;
}
function onKeyDown(e: KeyboardEvent) {
  if (open.value && e.key === "Escape") open.value = false;
}
onMounted(() => {
  document.addEventListener("pointerdown", onPointerDown);
  document.addEventListener("keydown", onKeyDown);
});
onUnmounted(() => {
  document.removeEventListener("pointerdown", onPointerDown);
  document.removeEventListener("keydown", onKeyDown);
});
</script>

<template>
  <div ref="rootRef" class="relative inline-block">
    <button
      type="button"
      :disabled="disabled"
      aria-haspopup="menu"
      :aria-expanded="open"
      aria-label="Unduh riwayat pemeriksaan"
      title="Unduh riwayat pemeriksaan"
      class="inline-flex h-10 w-10 shrink-0 cursor-pointer items-center justify-center rounded-full bg-white text-[#101820] shadow-[0_1px_4px_rgba(16,24,32,0.10)] transition-colors duration-200 hover:bg-[#FAFAFB] focus:outline-none focus-visible:ring-2 focus-visible:ring-[#354B60] disabled:cursor-not-allowed disabled:opacity-40"
      @click="open = !open"
    >
      <svg class="h-4 w-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
        <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4" />
        <polyline points="7 10 12 15 17 10" />
        <line x1="12" x2="12" y1="15" y2="3" />
      </svg>
    </button>
    <Transition name="vt-mac-pop">
      <div
        v-if="open"
        role="menu"
        aria-label="Format ekspor riwayat"
        class="origin-top-right absolute right-0 z-40 mt-2 min-w-[210px] rounded-xl border border-black/[0.06] bg-white p-1.5 shadow-[0_8px_24px_-6px_rgba(16,24,32,0.12)]"
      >
        <button type="button" role="menuitem" class="h-9 w-full cursor-pointer rounded-lg px-3 text-left text-[13px] font-medium text-[#101820] transition-colors duration-150 hover:bg-[#F4F5F7] focus:outline-none focus-visible:ring-2 focus-visible:ring-[#354B60]" @click="pick('pdf')">Unduh Riwayat (PDF)</button>
        <button type="button" role="menuitem" class="h-9 w-full cursor-pointer rounded-lg px-3 text-left text-[13px] font-medium text-[#101820] transition-colors duration-150 hover:bg-[#F4F5F7] focus:outline-none focus-visible:ring-2 focus-visible:ring-[#354B60]" @click="pick('xlsx')">Unduh Riwayat (Excel)</button>
      </div>
    </Transition>
  </div>
</template>
