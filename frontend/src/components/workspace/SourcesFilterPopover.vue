<script setup lang="ts">
import { onMounted, onUnmounted, ref } from "vue";

export type SourceFilterKind = "all" | "web" | "corpus";

defineProps<{ modelValue: SourceFilterKind }>();
const emit = defineEmits<{ (e: "update:modelValue", v: SourceFilterKind): void }>();

const OPTIONS: { key: SourceFilterKind; label: string }[] = [
  { key: "all", label: "Semua" },
  { key: "web", label: "Jurnal & Web" },
  { key: "corpus", label: "Korpus Lokal" },
];

const open = ref(false);
const rootRef = ref<HTMLElement | null>(null);

function selectOption(v: SourceFilterKind) {
  emit("update:modelValue", v);
  open.value = false;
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
      aria-haspopup="dialog"
      :aria-expanded="open"
      aria-label="Filter kategori sumber"
      title="Filter kategori sumber"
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

    <Transition name="vt-mac-pop">
      <div
        v-if="open"
        role="dialog"
        aria-label="Filter kategori sumber"
        class="origin-top-left absolute left-0 top-full z-30 mt-2 w-[172px] rounded-xl border border-black/[0.06] bg-white p-1.5 shadow-[0_8px_24px_-6px_rgba(16,24,32,0.12)]"
      >
        <p class="px-2.5 py-1.5 text-[11px] font-semibold uppercase tracking-wide text-[#354B60]">Kategori sumber</p>
        <div class="space-y-0.5" role="radiogroup" aria-label="Kategori sumber">
          <button
            v-for="opt in OPTIONS"
            :key="opt.key"
            type="button"
            role="radio"
            :aria-checked="modelValue === opt.key"
            class="w-full cursor-pointer rounded-lg px-2.5 py-1.5 text-left text-[13.5px] font-medium transition-colors focus:outline-none focus-visible:ring-2 focus-visible:ring-[#354B60]"
            :class="modelValue === opt.key ? 'bg-[#101820] text-white' : 'text-[#354B60] hover:bg-[#F4F5F7] hover:text-[#101820]'"
            @click="selectOption(opt.key)"
          ><span>{{ opt.label }}</span></button>
        </div>
      </div>
    </Transition>
  </div>
</template>
