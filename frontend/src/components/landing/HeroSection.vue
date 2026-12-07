<script setup lang="ts">
import { useSectionReveal } from "../../composables";
import HeroFeatureChips from "./HeroFeatureChips.vue";
import HeroParaphraseCard from "./HeroParaphraseCard.vue";
import HeroReportCard from "./HeroReportCard.vue";
import HeroSentencePanel from "./HeroSentencePanel.vue";

const { sectionRef, isVisible } = useSectionReveal({ threshold: 0.08, rootMargin: "0px" });

function scrollToReport() {
  document.getElementById("laporan-diagnostik")?.scrollIntoView({ behavior: "smooth" });
}
</script>

<template>
  <section
    ref="sectionRef"
    class="vt-section relative select-none pb-24 sm:pb-44"
    :class="{ 'is-visible': isVisible }"
    aria-label="Hero Utama VeriText AI"
  >
    <div class="relative z-10 mx-auto max-w-[1320px] px-3 sm:px-5">
      <div class="vt-reveal-zoom vt-d-3">
        <HeroFeatureChips />
      </div>

      <div class="relative z-20 mx-auto max-w-[980px] px-5 pt-16 text-center sm:pt-24">
        <h1 class="vt-reveal text-[40px] font-semibold leading-[1.06] tracking-[-0.045em] text-[#101820] sm:text-[60px] lg:text-[68px]">
          Periksa orisinalitas naskah
          <span class="block pb-1 italic font-medium bg-gradient-to-r from-[#101820] via-[#354B60] to-[#7394AC] bg-clip-text text-transparent">
            kalimat demi kalimat.
          </span>
        </h1>

        <p class="vt-reveal vt-d-1 mx-auto mt-6 max-w-[520px] text-[16px] leading-[1.65] text-[#354B60] sm:text-[18px]">
          Unggah naskah, lihat kalimat mana yang mirip sumber lain atau terindikasi ditulis AI, lalu perbaiki langsung.
        </p>

        <div class="vt-reveal vt-d-2 mt-9 flex flex-wrap items-center justify-center gap-3">
          <router-link
            to="/dashboard"
            class="inline-flex h-[52px] cursor-pointer items-center justify-center rounded-full bg-[#101820] px-8 text-[15px] font-semibold text-white shadow-[0_10px_24px_-8px_rgba(16,24,32,0.28)] transition-colors duration-200 hover:bg-[#354B60] focus:outline-none focus-visible:ring-2 focus-visible:ring-[#354B60] focus-visible:ring-offset-2"
          >
            Mulai periksa gratis
          </router-link>
          <button
            type="button"
            @click="scrollToReport"
            class="inline-flex h-[52px] cursor-pointer items-center justify-center rounded-full border border-black/[0.06] bg-white px-7 text-[15px] font-semibold text-[#101820] shadow-[0_2px_12px_-4px_rgba(16,24,32,0.06)] transition-colors duration-200 hover:bg-[#F4F5F7] focus:outline-none focus-visible:ring-2 focus-visible:ring-[#354B60] focus-visible:ring-offset-2"
          >
            Lihat contoh laporan
          </button>
        </div>
      </div>

      <div class="relative mx-auto mt-16 h-[300px] max-w-[1180px] px-5 sm:h-[372px]">
        <div class="vt-reveal-left vt-d-4 absolute bottom-0 left-0 hidden lg:block">
          <HeroReportCard :active="isVisible" />
        </div>
        <div class="vt-reveal-right vt-d-5 absolute bottom-0 right-0 hidden lg:block">
          <HeroParaphraseCard />
        </div>
        <div class="vt-reveal-zoom vt-d-3 relative mx-auto max-w-[560px]">
          <HeroSentencePanel />
        </div>
      </div>
    </div>
  </section>
</template>
