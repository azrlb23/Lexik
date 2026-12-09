<script setup lang="ts">
import { onMounted, onUnmounted, ref } from "vue";

export interface FilterOption {
  key: string;
  label: string;
}

defineProps<{
  label: string;
  options: FilterOption[];
  modelValue: string;
  secondaryLabel?: string;
  secondaryActive?: boolean;
}>();

const emit = defineEmits<{
  (e: "update:modelValue", v: string): void;
  (e: "toggleSecondary"): void;
}>();

const open = ref(false);
const rootRef = ref<HTMLElement | null>(null);

function selectOption(v: string) {
  emit("update:modelValue", v);
  open.value = false;
}
function toggleSec() {
  emit("toggleSecondary");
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
      :aria-label="`Filter ${label}`"
      :title="`Filter ${label}`"
      class="relative inline-flex h-9 w-9 shrink-0 cursor-pointer items-center justify-center rounded-full text-[#354B60] transition-colors duration-150 hover:text-[#101820] focus:outline-none focus-visible:ring-2 focus-visible:ring-[#354B60]"
      @click="open = !open"
    >
      <svg class="h-5 w-5" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
        <line x1="3" y1="4" x2="10" y2="4" /><line x1="14" y1="4" x2="21" y2="4" /><circle cx="12" cy="4" r="2" />
        <line x1="3" y1="12" x2="8" y2="12" /><line x1="12" y1="12" x2="21" y2="12" /><circle cx="10" cy="12" r="2" />
        <line x1="3" y1="20" x2="12" y2="20" /><line x1="16" y1="20" x2="21" y2="20" /><circle cx="14" cy="20" r="2" />
      </svg>
      <span v-if="modelValue || secondaryActive" class="absolute right-1.5 top-1.5 h-2 w-2 rounded-full bg-[#101820]" aria-hidden="true" />
    </button>

    <Transition name="vt-mac-pop">
      <div
        v-if="open"
        role="dialog"
        :aria-label="`Filter ${label}`"
        class="origin-top-right absolute right-0 top-full z-30 mt-2 w-[184px] rounded-xl border border-black/[0.06] bg-white p-1.5 shadow-[0_8px_24px_-6px_rgba(16,24,32,0.12)]"
      >
        <p class="px-2.5 py-1.5 text-[11px] font-semibold uppercase tracking-wide text-[#354B60]">{{ label }}</p>
        <div class="space-y-0.5" role="radiogroup" :aria-label="label">
          <button
            v-for="o in options"
            :key="o.key"
            type="button"
            role="radio"
            :aria-checked="modelValue === o.key"
            class="w-full cursor-pointer rounded-lg px-2.5 py-1.5 text-left text-[13.5px] font-medium transition-colors focus:outline-none focus-visible:ring-2 focus-visible:ring-[#354B60]"
            :class="modelValue === o.key ? 'bg-[#101820] text-white' : 'text-[#354B60] hover:bg-[#F4F5F7] hover:text-[#101820]'"
            @click="selectOption(o.key)"
          ><span>{{ o.label }}</span></button>
        </div>
        <div v-if="secondaryLabel" class="mt-1.5 border-t border-black/[0.06] pt-1.5">
          <button
            type="button"
            :aria-pressed="!!secondaryActive"
            class="w-full cursor-pointer rounded-lg px-2.5 py-1.5 text-left text-[13.5px] font-medium transition-colors focus:outline-none focus-visible:ring-2 focus-visible:ring-[#354B60]"
            :class="secondaryActive ? 'bg-[#101820] text-white' : 'text-[#354B60] hover:bg-[#F4F5F7] hover:text-[#101820]'"
            @click="toggleSec"
          ><span>{{ secondaryLabel }}</span></button>
        </div>
      </div>
    </Transition>
  </div>
</template>
