<script setup lang="ts">
import { useSectionReveal } from "../composables";
import VeriTextLogo from "./common/VeriTextLogo.vue";

const { sectionRef, isVisible } = useSectionReveal({ threshold: 0.06, rootMargin: "0px" });

const links = [
  { name: "Ringkasan", to: "/dashboard" },
  { name: "Token", to: "/billing" },
  { name: "Verifikasi Sertifikat", to: "/verify" },
  { name: "Kebijakan Privasi", to: "/privasi" },
  { name: "Ketentuan Layanan", to: "/ketentuan" },
];
</script>

<template>
  <footer
    ref="sectionRef"
    class="vt-section relative mt-16 w-full select-none overflow-hidden font-sans sm:mt-24"
    :class="{ 'is-visible': isVisible }"
    aria-label="Footer Lexik"
  >
    <div class="relative mx-auto max-w-[1240px] px-6 pt-8 sm:px-8">
      <div class="flex flex-col gap-12 md:flex-row md:items-start md:justify-between">
        <div class="vt-reveal-left max-w-md">
          <router-link
            to="/"
            class="inline-flex h-11 items-center rounded focus:outline-none focus-visible:ring-2 focus-visible:ring-[#354B60]"
          >
            <VeriTextLogo :size="28" />
          </router-link>
          <p class="mt-4 text-[15px] leading-[1.65] text-[#354B60]">
            Platform audit orisinalitas naskah dengan pemeriksaan kata, makna, dan gaya tulisan.
          </p>
          <router-link
            to="/dashboard"
            class="vt-btn-dark mt-6 inline-flex h-9 cursor-pointer items-center rounded-lg px-4 text-[13.5px] font-semibold"
          >
            Mulai periksa gratis
          </router-link>
        </div>

        <nav class="vt-reveal-right vt-d-1 md:min-w-[220px]" aria-label="Tautan singkat">
          <h5 class="text-[13px] font-medium text-[#354B60]">Tautan singkat</h5>
          <ul class="mt-2 text-[15px] text-[#101820]">
            <li v-for="l in links" :key="l.to">
              <router-link
                :to="l.to"
                class="inline-flex min-h-[44px] items-center rounded transition-colors duration-200 hover:text-[#354B60] focus:outline-none focus-visible:ring-2 focus-visible:ring-[#354B60]"
              >
                {{ l.name }}
              </router-link>
            </li>
          </ul>
        </nav>
      </div>

      <p class="vt-reveal vt-d-2 mt-14 text-[13px] text-[#354B60]">&copy; 2026 Tim Pengembang Lexik. Seluruh hak dilindungi.</p>
    </div>

    <div class="vt-reveal vt-d-3 pointer-events-none relative mt-6 h-[clamp(70px,13vw,190px)] overflow-hidden text-center" aria-hidden="true">
      <span
        class="block bg-gradient-to-b from-[#354B60]/20 to-transparent bg-clip-text text-[clamp(90px,21vw,320px)] font-bold leading-[0.9] tracking-[-0.06em] text-transparent"
      >lexik</span>
    </div>
  </footer>
</template>
