<script setup lang="ts">
import { useSectionReveal } from "../../composables";

const { sectionRef, isVisible } = useSectionReveal({ threshold: 0.08, rootMargin: "0px" });

type IconKey = "book" | "globe" | "database" | "check";

interface ArcPill {
  label: string;
  url: string;
  icon: IconKey;
  pos: string;
  anim: "animate-float-a" | "animate-float-b";
  accent?: boolean;
}

const ARC_PILLS: ArcPill[] = [
  { label: "DOAJ · 13.8K", url: "https://doaj.org", icon: "book", pos: "left-1/2 top-[4%] -translate-x-1/2", anim: "animate-float-a" },
  { label: "OpenAlex · 69.8K", url: "https://openalex.org", icon: "check", pos: "left-[10%] md:left-[14%] top-[34%]", anim: "animate-float-b", accent: true },
  { label: "Crossref · 11.8K", url: "https://www.crossref.org", icon: "database", pos: "right-[11%] md:right-[15%] top-[28%]", anim: "animate-float-a" },
  { label: "arXiv · 3.9K", url: "https://arxiv.org", icon: "globe", pos: "right-[4%] md:right-[8%] top-[57%]", anim: "animate-float-b" },
  { label: "Europe PMC · 499", url: "https://europepmc.org", icon: "book", pos: "left-1/2 top-[34%] -translate-x-1/2", anim: "animate-float-a" },
  { label: "Wikipedia · 453", url: "https://id.wikipedia.org", icon: "globe", pos: "left-[21%] md:left-[24%] top-[57%]", anim: "animate-float-b" },
  { label: "OAI-PMH OJS · 288", url: "https://scholarhub.ui.ac.id", icon: "database", pos: "right-[20%] md:right-[23%] top-[53%]", anim: "animate-float-a" },
];

const METRICS = [
  { value: "100.8K+", label: "Dokumen Korpus" },
  { value: "862K+", label: "Chunk Kalimat" },
  { value: "7+", label: "Sumber Terbuka" },
];

const SOURCE_GROUPS: { label: string; url: string; icon: IconKey }[] = [
  { label: "OpenAlex ID & EN", url: "https://openalex.org", icon: "check" },
  { label: "DOAJ & Crossref", url: "https://doaj.org", icon: "book" },
  { label: "arXiv & Europe PMC", url: "https://arxiv.org", icon: "database" },
  { label: "Wikipedia & OJS", url: "https://id.wikipedia.org", icon: "globe" },
];

const ICON_PATHS: Record<IconKey, string[]> = {
  book: ["M4 19.5A2.5 2.5 0 0 1 6.5 17H20", "M6.5 2H20v20H6.5A2.5 2.5 0 0 1 4 19.5v-15A2.5 2.5 0 0 1 6.5 2z"],
  globe: ["M12 2a10 10 0 1 0 0 20 10 10 0 0 0 0-20z", "M2 12h20", "M12 2a14.5 14.5 0 0 0 0 20 14.5 14.5 0 0 0 0-20z"],
  database: ["M12 3c-4.4 0-8 1.3-8 3s3.6 3 8 3 8-1.3 8-3-3.6-3-8-3z", "M4 6v6c0 1.7 3.6 3 8 3s8-1.3 8-3V6", "M4 12v6c0 1.7 3.6 3 8 3s8-1.3 8-3v-6"],
  check: ["M20 6L9 17l-5-5"],
};

const HOVER_CLASS = "cursor-pointer transition-all duration-200 hover:-translate-y-0.5 hover:border-black/20 hover:shadow-[0_10px_24px_-8px_rgba(16,24,32,0.16)] focus:outline-none focus-visible:ring-2 focus-visible:ring-[#354B60]";

const pillClass = (accent?: boolean) =>
  accent
    ? `border-[#047857]/20 bg-[#ECFDF5] text-[#047857] ${HOVER_CLASS}`
    : `border-black/[0.08] bg-white/95 text-[#101820] ${HOVER_CLASS}`;
</script>

<template>
  <section
    ref="sectionRef"
    class="vt-section mx-auto max-w-[1200px] px-4 py-14 sm:px-6 sm:py-20"
    :class="{ 'is-visible': isVisible }"
    aria-label="Basis Korpus Ilmiah Terbuka"
  >
    <div class="hidden sm:block relative mx-auto max-w-[960px] h-[320px] md:h-[360px]">
      <svg class="pointer-events-none absolute inset-0 h-full w-full" viewBox="0 0 900 320" fill="none" aria-hidden="true">
        <defs>
          <linearGradient id="vt-corpus-arc" x1="0" y1="20" x2="0" y2="320" gradientUnits="userSpaceOnUse">
            <stop offset="0%" stop-color="#101820" stop-opacity="0.12" />
            <stop offset="70%" stop-color="#101820" stop-opacity="0.08" />
            <stop offset="100%" stop-color="#101820" stop-opacity="0" />
          </linearGradient>
        </defs>
        <path d="M 150 320 A 300 300 0 0 1 750 320" stroke="url(#vt-corpus-arc)" stroke-width="1" />
        <path d="M 255 320 A 195 195 0 0 1 645 320" stroke="url(#vt-corpus-arc)" stroke-width="1" />
      </svg>
      <div
        v-for="pill in ARC_PILLS"
        :key="pill.label"
        class="absolute"
        :class="pill.pos"
      >
        <a
          :href="pill.url"
          target="_blank"
          rel="noopener noreferrer"
          class="vt-reveal-zoom inline-flex items-center gap-1.5 rounded-full border px-4 py-2 text-[13px] font-semibold whitespace-nowrap shadow-[0_6px_20px_-8px_rgba(16,24,32,0.12)]"
          :class="[pill.anim, pillClass(pill.accent)]"
        >
          <svg class="h-3.5 w-3.5 shrink-0" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
            <path v-for="(d, i) in ICON_PATHS[pill.icon]" :key="i" :d="d" />
          </svg>
          <span>{{ pill.label }}</span>
        </a>
      </div>
    </div>

    <div class="flex flex-wrap justify-center gap-2 sm:hidden mb-6">
      <a
        v-for="pill in ARC_PILLS"
        :key="pill.label"
        :href="pill.url"
        target="_blank"
        rel="noopener noreferrer"
        class="inline-flex items-center gap-1.5 rounded-full border px-4 py-2 text-[13px] font-semibold shadow-[0_6px_20px_-8px_rgba(16,24,32,0.12)]"
        :class="pillClass(pill.accent)"
      >
        <svg class="h-3.5 w-3.5 shrink-0" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
          <path v-for="(d, i) in ICON_PATHS[pill.icon]" :key="i" :d="d" />
        </svg>
        <span>{{ pill.label }}</span>
      </a>
    </div>

    <div class="vt-reveal vt-d-1 -mt-4 sm:-mt-20 relative z-10 flex flex-wrap items-baseline justify-center gap-10 sm:gap-16 text-center">
      <div v-for="m in METRICS" :key="m.label">
        <div class="text-[40px] sm:text-[50px] font-bold leading-none tracking-[-0.04em] tabular-nums text-[#101820]">
          {{ m.value }}
        </div>
        <div class="mt-1.5 text-[13px] font-semibold text-[#354B60]">
          {{ m.label }}
        </div>
      </div>
    </div>

    <h2 class="vt-reveal vt-d-2 mt-9 text-center text-[30px] sm:text-[40px] font-bold leading-[1.15] tracking-[-0.035em] text-[#101820]">
      Basis Korpus Ilmiah Terbuka & Terindeks
    </h2>

    <div class="vt-reveal vt-d-3 mt-7 flex flex-wrap items-center justify-center gap-3">
      <a
        v-for="group in SOURCE_GROUPS"
        :key="group.label"
        :href="group.url"
        target="_blank"
        rel="noopener noreferrer"
        class="inline-flex items-center gap-2 rounded-lg border border-black/[0.08] bg-white/80 px-3.5 py-2 text-[13px] font-semibold text-[#354B60]"
        :class="HOVER_CLASS"
      >
        <svg class="h-3.5 w-3.5 shrink-0 text-[#354B60]" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
          <path v-for="(d, i) in ICON_PATHS[group.icon]" :key="i" :d="d" />
        </svg>
        <span>{{ group.label }}</span>
      </a>
    </div>
  </section>
</template>
