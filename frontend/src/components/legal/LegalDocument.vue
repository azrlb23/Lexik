<script setup lang="ts">
export interface LegalSection {
  title: string;
  body: string;
}

defineProps<{
  title: string;
  intro: string;
  updated: string;
  sections: LegalSection[];
  related: { to: string; label: string };
}>();
</script>

<template>
  <div class="mx-auto max-w-[760px] px-4 pb-24 pt-6 text-[#101820] sm:px-6 sm:pt-8">
    <router-link
      to="/"
      class="inline-flex min-h-[44px] items-center gap-1.5 rounded text-[13.5px] font-medium text-[#354B60] transition-colors duration-200 hover:text-[#101820] focus:outline-none focus-visible:ring-2 focus-visible:ring-[#354B60]"
    >
      <svg class="h-4 w-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="m15 18-6-6 6-6" /></svg>
      Kembali ke beranda
    </router-link>

    <header class="mt-2 border-b border-black/[0.06] pb-5">
      <h1 class="text-[26px] font-semibold leading-tight tracking-[-0.03em] sm:text-[30px]">{{ title }}</h1>
      <p class="mt-2 text-[14.5px] leading-relaxed text-[#354B60]">{{ intro }}</p>
      <p class="mt-1.5 text-[12.5px] text-[#354B60]">Pembaruan terakhir: {{ updated }}</p>
    </header>

    <article class="divide-y divide-black/[0.05]">
      <section v-for="sec in sections" :key="sec.title" class="py-5">
        <h2 class="text-[15.5px] font-semibold tracking-[-0.01em]">{{ sec.title }}</h2>
        <p class="mt-1.5 text-[14px] leading-[1.7] text-[#354B60]">{{ sec.body }}</p>
      </section>
    </article>

    <nav class="mt-6 flex flex-wrap items-center justify-between gap-3 border-t border-black/[0.06] pt-5" aria-label="Dokumen terkait">
      <span class="text-[13px] text-[#354B60]">Dokumen terkait</span>
      <router-link
        :to="related.to"
        class="vt-btn-light inline-flex h-10 cursor-pointer items-center rounded-lg px-4 text-[13.5px] font-semibold text-[#101820] focus:outline-none focus-visible:ring-2 focus-visible:ring-[#354B60] focus-visible:ring-offset-2"
      >{{ related.label }}</router-link>
    </nav>
  </div>
</template>
