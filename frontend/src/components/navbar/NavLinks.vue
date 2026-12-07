<script setup lang="ts">
interface LinkItem { name: string; to: string }
defineProps<{ links: LinkItem[]; isActive: (to: string) => boolean; flat?: boolean }>();
</script>

<template>
  <nav class="flex items-center gap-5" aria-label="Navigasi utama">
    <router-link
      v-for="item in links"
      :key="item.to"
      :to="item.to"
      :class="[
        flat
          ? 'inline-flex h-14 items-center border-b-2 text-[13.5px] transition-colors duration-200 focus:outline-none focus-visible:ring-2 focus-visible:ring-[#354B60]'
          : 'inline-flex h-9 items-center text-[13.5px] transition-colors duration-200 focus:outline-none focus-visible:ring-2 focus-visible:ring-[#0F766E]',
        flat
          ? (isActive(item.to) ? 'border-[#101820] font-semibold text-[#101820]' : 'border-transparent font-medium text-[#354B60] hover:text-[#101820]')
          : (isActive(item.to) ? 'font-semibold text-[#14111C]' : 'font-medium text-[#5E5A6B] hover:text-[#14111C]'),
      ]"
    >
      {{ item.name }}
    </router-link>
  </nav>
</template>
