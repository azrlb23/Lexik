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
    <div role="radiogroup" aria-label="Kedalaman pemeriksaan" class="grid grid-cols-1 gap-2.5 sm:grid-cols-2">
      <button
        v-for="o in options"
        :key="o.key"
        type="button"
        role="radio"
        :aria-checked="modelValue === o.key"
        class="flex w-full cursor-pointer items-start justify-between gap-3 rounded-2xl border-0 px-4 py-3 text-left transition-all duration-200 focus:outline-none focus-visible:ring-2 focus-visible:ring-[#354B60]"
        :class="modelValue === o.key
          ? 'bg-white shadow-[0_2px_10px_-3px_rgba(16,24,32,0.08)]'
          : 'bg-[#F4F5F7]/75 hover:bg-[#F4F5F7]'"
        @click="$emit('update:modelValue', o.key)"
      >
        <div class="flex items-start gap-2.5">
          <span
            class="mt-1 flex h-4 w-4 shrink-0 items-center justify-center rounded-full border transition-colors"
            :class="modelValue === o.key ? 'border-[#354B60] bg-[#F4F5F7]' : 'border-[#354B60]/30'"
            aria-hidden="true"
          >
            <span v-if="modelValue === o.key" class="h-2 w-2 rounded-full bg-[#354B60]" />
          </span>
          <div>
            <div class="text-[14.5px] font-semibold tracking-[-0.015em] text-[#101820]">{{ o.title }}</div>
            <p class="mt-0.5 text-[12.5px] leading-[1.45] text-[#354B60]">{{ o.desc }}</p>
          </div>
        </div>
        <span
          class="mt-0.5 shrink-0 text-[12.5px] font-medium"
          :class="modelValue === o.key ? 'text-[#354B60]' : 'text-[#7394AC]'"
        >
          {{ o.note }}
        </span>
      </button>
    </div>
  </div>
</template>
