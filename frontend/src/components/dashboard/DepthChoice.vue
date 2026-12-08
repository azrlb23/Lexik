<script setup lang="ts">
type Depth = "FULL" | "TIER1_ONLY";

defineProps<{ modelValue: Depth }>();
defineEmits<{ (e: "update:modelValue", value: Depth): void }>();

const options: { key: Depth; title: string; desc: string; note: string }[] = [
  { key: "FULL", title: "Audit penuh", desc: "Kecocokan kata, makna, pola tulisan AI, dan pencarian web", note: "Paling lengkap" },
  { key: "TIER1_ONLY", title: "Pindai cepat", desc: "Kecocokan kata dan pola dasar, tanpa pencarian web", note: "Lebih singkat" },
];
</script>

<template>
  <div>
    <div class="mb-3 text-[13px] font-medium text-[#354B60]">Kedalaman pemeriksaan</div>
    <div role="radiogroup" aria-label="Kedalaman pemeriksaan" class="grid grid-cols-1 gap-3 sm:grid-cols-2">
      <button
        v-for="o in options"
        :key="o.key"
        type="button"
        role="radio"
        :aria-checked="modelValue === o.key"
        class="group relative flex w-full cursor-pointer flex-col justify-between rounded-xl border bg-white p-4 text-left transition-all duration-200 focus:outline-none focus-visible:ring-2 focus-visible:ring-[#354B60]"
        :class="modelValue === o.key
          ? 'border-[#101820] shadow-[0_4px_14px_-4px_rgba(16,24,32,0.1)]'
          : 'border-black/[0.08] hover:border-black/[0.2]'"
        @click="$emit('update:modelValue', o.key)"
      >
        <div class="flex w-full items-center justify-between gap-2">
          <div class="flex items-center gap-2">
            <svg v-if="o.key === 'FULL'" class="h-4 w-4 text-[#101820]" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" aria-hidden="true">
              <path stroke-linecap="round" stroke-linejoin="round" d="M12 2L2 7l10 5 10-5-10-5zM2 17l10 5 10-5M2 12l10 5 10-5" />
            </svg>
            <svg v-else class="h-4 w-4 text-[#354B60]" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" aria-hidden="true">
              <path stroke-linecap="round" stroke-linejoin="round" d="M13 2L3 14h9l-1 8 10-12h-9l1-8z" />
            </svg>
            <span class="text-[14px] font-semibold tracking-[-0.015em] text-[#101820]">{{ o.title }}</span>
          </div>
          <span
            class="flex h-4 w-4 shrink-0 items-center justify-center rounded-full border transition-colors"
            :class="modelValue === o.key ? 'border-[#101820] bg-[#101820]' : 'border-black/[0.2] bg-white'"
            aria-hidden="true"
          >
            <span v-if="modelValue === o.key" class="h-1.5 w-1.5 rounded-full bg-white" />
          </span>
        </div>
        <p class="mt-2 text-[12.5px] leading-[1.45] text-[#354B60]">{{ o.desc }}</p>
        <span
          class="mt-2.5 text-[11.5px] font-medium"
          :class="modelValue === o.key ? 'text-[#101820]' : 'text-[#7394AC]'"
        >
          {{ o.note }}
        </span>
      </button>
    </div>
  </div>
</template>
