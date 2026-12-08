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
  <span class="inline-flex items-center gap-2 select-none">
    <svg
      :width="size"
      :height="size"
      viewBox="0 0 84 84"
      fill="none"
      class="shrink-0"
      aria-hidden="true"
    >
      <rect x="2" y="4" width="22" height="50" rx="11" fill="#101820" />
      <circle cx="13" cy="70" r="11" fill="#7394AC" />
      <rect x="31" y="23" width="22" height="57" rx="11" fill="#354B60" />
      <rect x="60" y="46" width="22" height="34" rx="11" fill="#101820" />
    </svg>
    <span v-if="showWordmark" class="text-[20px] font-bold tracking-[-0.04em] text-[#101820]">
      lexik
    </span>
  </span>
</template>
