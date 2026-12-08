<script setup lang="ts">
withDefaults(
  defineProps<{
    size?: number;
    showWordmark?: boolean;
  }>(),
  { size: 26, showWordmark: true }
);
</script>

<template>
  <span class="inline-flex items-center gap-2.5 select-none">
    <svg
      :width="size"
      :height="size"
      viewBox="0 0 32 32"
      fill="none"
      class="shrink-0"
      aria-hidden="true"
    >
      <rect width="32" height="32" rx="7" fill="#101820" />
      <path d="M8.5 11.5L14.2 22L23.5 9.5" stroke="#FFFFFF" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round" />
      <circle cx="23.5" cy="21" r="2" fill="#7394AC" />
    </svg>
    <span v-if="showWordmark" class="text-[18px] font-semibold tracking-[-0.03em] text-[#101820]">
      VeriText <span class="text-[#354B60]">AI</span>
    </span>
  </span>
</template>
