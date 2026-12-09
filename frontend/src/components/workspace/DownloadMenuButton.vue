<script setup lang="ts">
import { computed, onMounted, onUnmounted, ref } from "vue";
import { useRouter } from "vue-router";
import { useAuthStore } from "../../stores/auth";

const props = defineProps<{ exporting?: boolean; exportingDoc?: boolean }>();
const emit = defineEmits<{ (e: "download"): void; (e: "downloadDoc", format: "docx" | "pdf"): void }>();
const router = useRouter();
const authStore = useAuthStore();
const menuOpen = ref(false);
const menuRef = ref<HTMLElement | null>(null);
const isFree = computed(() => authStore.role === "FREE");
const busy = computed(() => Boolean(props.exporting || props.exportingDoc));

function pick(action: "cert" | "docx" | "pdf") {
  menuOpen.value = false;
  if (action === "cert") emit("download");
  else emit("downloadDoc", action);
}
function onDocClick(e: MouseEvent) {
  if (menuOpen.value && menuRef.value && !menuRef.value.contains(e.target as Node)) menuOpen.value = false;
}
onMounted(() => document.addEventListener("click", onDocClick));
onUnmounted(() => document.removeEventListener("click", onDocClick));
</script>

<template>
  <button
    v-if="isFree"
    type="button"
    aria-label="Unduh dokumen (Premium)"
    title="Unduh dokumen (Premium)"
    class="inline-flex h-10 w-10 cursor-pointer items-center justify-center rounded-full text-[#354B60] transition-colors hover:text-[#101820] focus:outline-none focus-visible:ring-2 focus-visible:ring-[#354B60]"
    @click="router.push('/billing')"
  >
    <svg class="h-5 w-5" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4" /><polyline points="7 10 12 15 17 10" /><line x1="12" y1="15" x2="12" y2="3" /></svg>
  </button>
  <div v-else ref="menuRef" class="relative" @keydown.esc="menuOpen = false">
    <button
      type="button"
      :disabled="busy"
      aria-haspopup="menu"
      :aria-expanded="menuOpen"
      aria-label="Unduh dokumen"
      title="Unduh dokumen"
      class="inline-flex h-10 w-10 cursor-pointer items-center justify-center rounded-full text-[#354B60] transition-colors hover:text-[#101820] focus:outline-none focus-visible:ring-2 focus-visible:ring-[#354B60] disabled:opacity-40"
      :class="menuOpen ? 'text-[#101820]' : ''"
      @click="menuOpen = !menuOpen"
    >
      <svg class="h-5 w-5" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4" /><polyline points="7 10 12 15 17 10" /><line x1="12" y1="15" x2="12" y2="3" /></svg>
    </button>
    <Transition name="vt-mac-pop">
      <div v-if="menuOpen" role="menu" class="origin-top-left absolute left-0 z-40 mt-2 min-w-[220px] rounded-xl border border-black/[0.06] bg-white p-1.5 shadow-[0_8px_24px_-6px_rgba(16,24,32,0.12)]">
        <button type="button" role="menuitem" class="h-9 w-full cursor-pointer rounded-lg px-3 text-left text-[13px] font-medium text-[#101820] transition-colors duration-150 hover:bg-[#F4F5F7] focus:outline-none focus-visible:ring-2 focus-visible:ring-[#354B60]" @click="pick('cert')">Sertifikat Audit (PDF)</button>
        <button type="button" role="menuitem" class="h-9 w-full cursor-pointer rounded-lg px-3 text-left text-[13px] font-medium text-[#101820] transition-colors duration-150 hover:bg-[#F4F5F7] focus:outline-none focus-visible:ring-2 focus-visible:ring-[#354B60]" @click="pick('docx')">Naskah Revisi (DOCX)</button>
        <button type="button" role="menuitem" class="h-9 w-full cursor-pointer rounded-lg px-3 text-left text-[13px] font-medium text-[#101820] transition-colors duration-150 hover:bg-[#F4F5F7] focus:outline-none focus-visible:ring-2 focus-visible:ring-[#354B60]" @click="pick('pdf')">Naskah Revisi (PDF)</button>
      </div>
    </Transition>
  </div>
</template>
