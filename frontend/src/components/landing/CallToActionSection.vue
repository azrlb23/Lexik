<script setup lang="ts">
import { useSectionReveal } from "../../composables";

const { sectionRef, isVisible } = useSectionReveal({ threshold: 0.15 });
</script>

<template>
  <section
    ref="sectionRef"
    class="vt-section select-none px-3 pb-16 sm:px-5 sm:pb-24"
    :class="{ 'is-visible': isVisible }"
    aria-label="Ajakan bertindak"
  >
    <div class="mx-auto max-w-[1320px]">
      <div class="rounded-xl border border-black/[0.06] bg-white px-6 py-12 text-center shadow-[0_2px_12px_-4px_rgba(16,24,32,0.06)] sm:px-12">
        <h2 class="vt-reveal-zoom mx-auto max-w-2xl text-[32px] font-semibold leading-[1.12] tracking-[-0.04em] text-[#101820] sm:text-[44px]">
          Sering khawatir sebelum kumpul naskah?
        </h2>

        <p class="vt-reveal vt-d-1 mx-auto mt-4 max-w-xl text-[15.5px] leading-[1.6] text-[#354B60]">
          Periksa kemiripan, deteksi pola AI, dan perbaiki naskah secara privat sebelum dikumpulkan.
        </p>

        <div class="vt-reveal vt-d-2 mt-8">
          <router-link
            to="/dashboard"
            class="inline-flex h-[52px] cursor-pointer items-center justify-center rounded-full bg-[#101820] px-9 text-[15px] font-semibold text-white shadow-[0_10px_24px_-8px_rgba(16,24,32,0.28)] transition-colors duration-200 hover:bg-[#354B60] focus:outline-none focus-visible:ring-2 focus-visible:ring-[#354B60] focus-visible:ring-offset-2"
          >
            Mulai periksa gratis
          </router-link>
        </div>

        <p class="vt-reveal vt-d-3 mt-4 text-[13px] text-[#354B60]">
          5 token gratis saat daftar.
        </p>
      </div>
    </div>
  </section>
</template>
