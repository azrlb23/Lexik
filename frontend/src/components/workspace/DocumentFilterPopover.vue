<script setup lang="ts">
import { onMounted, onUnmounted, ref } from "vue";

type Kind = "RED" | "ORANGE" | "YELLOW" | "RESOLVED_GREEN";
defineProps<{
  mode: "doc" | "pdf";
  layers: Record<Kind, boolean>;
  onlyHighlighted: boolean;
  kinds: { key: Kind; label: string; bg: string }[];
}>();
const emit = defineEmits<{
  (e: "update:mode", v: "doc" | "pdf"): void;
  (e: "toggle-layer", key: Kind): void;
  (e: "update:onlyHighlighted", v: boolean): void;
}>();

const open = ref(false);
const rootRef = ref<HTMLElement | null>(null);
const TABS = [
  { key: "doc", label: "Dokumen & Sunting" },
  { key: "pdf", label: "Pratinjau PDF Asli" },
] as const;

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
      aria-haspopup="dialog"
      :aria-expanded="open"
      aria-label="Filter tampilan dan sorotan"
      title="Filter tampilan dan sorotan"
      class="inline-flex h-10 w-10 cursor-pointer items-center justify-center rounded-full text-[#354B60] transition-colors duration-200 hover:text-[#101820] focus:outline-none focus-visible:ring-2 focus-visible:ring-[#354B60]"
      :class="open ? 'text-[#101820]' : ''"
      @click="open = !open"
    >
      <svg class="h-5 w-5" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
        <line x1="3" y1="4" x2="10" y2="4" />
        <line x1="14" y1="4" x2="21" y2="4" />
        <circle cx="12" cy="4" r="2" />
        <line x1="3" y1="12" x2="8" y2="12" />
        <line x1="12" y1="12" x2="21" y2="12" />
        <circle cx="10" cy="12" r="2" />
        <line x1="3" y1="20" x2="12" y2="20" />
        <line x1="16" y1="20" x2="21" y2="20" />
        <circle cx="14" cy="20" r="2" />
      </svg>
    </button>

    <div
      v-if="open"
      role="dialog"
      aria-label="Pengaturan tampilan dan saringan sorotan"
      class="absolute left-0 top-full z-30 mt-2 w-[280px] rounded-xl border border-black/[0.06] bg-white p-3.5 shadow-[0_8px_24px_-6px_rgba(16,24,32,0.12)] sm:w-[300px]"
    >
      <div class="space-y-3">
        <div>
          <p class="mb-1.5 text-[11px] font-semibold uppercase tracking-wide text-[#354B60]">Mode tampilan</p>
          <div class="grid grid-cols-2 rounded-lg bg-[#F4F5F7] p-1" role="tablist" aria-label="Mode tampilan naskah">
            <button
              v-for="t in TABS"
              :key="t.key"
              type="button"
              role="tab"
              :aria-selected="mode === t.key"
              class="h-8 cursor-pointer rounded-md px-2.5 text-[12px] font-semibold transition-colors duration-200 focus:outline-none focus-visible:ring-2 focus-visible:ring-[#354B60]"
              :class="mode === t.key ? 'bg-[#101820] text-white' : 'text-[#354B60] hover:text-[#101820]'"
              @click="emit('update:mode', t.key)"
            >
              {{ t.label }}
            </button>
          </div>
        </div>

        <div>
          <div class="mb-1.5 flex items-center justify-between gap-2">
            <p class="text-[11px] font-semibold uppercase tracking-wide text-[#354B60]">Jenis sorotan</p>
            <span v-if="mode === 'pdf'" class="text-[11px] text-[#354B60]">Berlaku di Dokumen &amp; Sunting</span>
          </div>
          <div class="grid grid-cols-2 gap-1.5" role="group" aria-label="Saring sorotan">
            <button
              v-for="k in kinds"
              :key="k.key"
              type="button"
              :aria-pressed="layers[k.key]"
              class="inline-flex h-8 cursor-pointer items-center justify-center rounded-lg px-2.5 text-[12.5px] font-medium text-[#101820] transition-all duration-200 focus:outline-none focus-visible:ring-2 focus-visible:ring-[#354B60]"
              :class="[k.bg, layers[k.key] ? 'ring-1 ring-[#101820]/20' : 'opacity-45']"
              @click="emit('toggle-layer', k.key)"
            >
              {{ k.label }}
            </button>
          </div>
        </div>

        <div>
          <p class="mb-1.5 text-[11px] font-semibold uppercase tracking-wide text-[#354B60]">Fokus</p>
          <button
            type="button"
            :aria-pressed="onlyHighlighted"
            class="inline-flex h-9 w-full cursor-pointer items-center justify-between rounded-lg px-3 text-[13px] font-semibold transition-colors duration-200 focus:outline-none focus-visible:ring-2 focus-visible:ring-[#354B60]"
            :class="onlyHighlighted ? 'bg-[#101820] text-white' : 'bg-[#F4F5F7] text-[#354B60] hover:bg-[#E4EEF3] hover:text-[#101820]'"
            @click="emit('update:onlyHighlighted', !onlyHighlighted)"
          >
            <span>Hanya bagian tersorot</span>
            <span class="text-[12px] font-medium">{{ onlyHighlighted ? 'Aktif' : 'Nonaktif' }}</span>
          </button>
        </div>
      </div>
    </div>
  </div>
</template>
