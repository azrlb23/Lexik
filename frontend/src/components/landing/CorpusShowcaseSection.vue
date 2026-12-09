<script setup lang="ts">
import { useSectionReveal } from "../../composables";

const { sectionRef, isVisible } = useSectionReveal({ threshold: 0.08, rootMargin: "0px" });

type IconKey = "book" | "globe" | "database" | "check";

interface ArcPill {
  label: string;
  icon: IconKey;
  pos: string;
  accent?: boolean;
}

const ARC_PILLS: ArcPill[] = [
  { label: "DOAJ · 13.8K", icon: "book", pos: "left-1/2 top-[4%] -translate-x-1/2" },
  { label: "OpenAlex · 69.8K", icon: "check", pos: "left-[10%] md:left-[14%] top-[34%]", accent: true },
  { label: "Crossref · 11.8K", icon: "database", pos: "right-[11%] md:right-[15%] top-[28%]" },
  { label: "arXiv · 3.9K", icon: "globe", pos: "right-[4%] md:right-[8%] top-[57%]" },
  { label: "Europe PMC · 499", icon: "book", pos: "left-1/2 top-[34%] -translate-x-1/2" },
  { label: "Wikipedia · 453", icon: "globe", pos: "left-[21%] md:left-[24%] top-[57%]" },
  { label: "OAI-PMH OJS · 288", icon: "database", pos: "right-[20%] md:right-[23%] top-[53%]" },
];

const METRICS = [
  { value: "100.8K+", label: "Dokumen Korpus" },
  { value: "862K+", label: "Chunk Kalimat" },
  { value: "7+", label: "Sumber Terbuka" },
];

const SOURCE_GROUPS: { label: string; icon: IconKey }[] = [
  { label: "OpenAlex ID & EN", icon: "check" },
  { label: "DOAJ & Crossref", icon: "book" },
  { label: "arXiv & Europe PMC", icon: "database" },
  { label: "Wikipedia & OJS", icon: "globe" },
];

const ICON_PATHS: Record<IconKey, string[]> = {
  book: ["M4 19.5A2.5 2.5 0 0 1 6.5 17H20", "M6.5 2H20v20H6.5A2.5 2.5 0 0 1 4 19.5v-15A2.5 2.5 0 0 1 6.5 2z"],
  globe: ["M12 2a10 10 0 1 0 0 20 10 10 0 0 0 0-20z", "M2 12h20", "M12 2a14.5 14.5 0 0 0 0 20 14.5 14.5 0 0 0 0-20z"],
  database: ["M12 3c-4.4 0-8 1.3-8 3s3.6 3 8 3 8-1.3 8-3-3.6-3-8-3z", "M4 6v6c0 1.7 3.6 3 8 3s8-1.3 8-3V6", "M4 12v6c0 1.7 3.6 3 8 3s8-1.3 8-3v-6"],
  check: ["M20 6L9 17l-5-5"],
};

const pillClass = (accent?: boolean) =>
  accent
    ? "border-[#047857]/20 bg-[#ECFDF5] text-[#047857]"
    : "border-black/[0.08] bg-white/95 text-[#101820]";
</script>

<template>
  <section
    ref="sectionRef"
    class="vt-section mx-auto max-w-[1080px] px-4 py-6 sm:px-6 sm:py-10"
    :class="{ 'is-visible': isVisible }"
    aria-label="Basis Korpus Ilmiah Terbuka"
  >
    <div class="hidden sm:block relative mx-auto max-w-[820px] h-[270px] md:h-[300px]">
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
        class="vt-reveal-zoom absolute inline-flex items-center gap-1.5 rounded-full border px-3 py-1.5 text-[12px] font-medium whitespace-nowrap shadow-[0_6px_20px_-8px_rgba(16,24,32,0.12)]"
        :class="[pill.pos, pillClass(pill.accent)]"
      >
        <svg class="h-3.5 w-3.5 shrink-0" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
          <path v-for="(d, i) in ICON_PATHS[pill.icon]" :key="i" :d="d" />
        </svg>
        <span>{{ pill.label }}</span>
      </div>
    </div>

    <div class="flex flex-wrap justify-center gap-2 sm:hidden mb-6">
      <div
        v-for="pill in ARC_PILLS"
        :key="pill.label"
        class="inline-flex items-center gap-1.5 rounded-full border px-3 py-1 text-[12px] font-medium shadow-[0_6px_20px_-8px_rgba(16,24,32,0.12)]"
        :class="pillClass(pill.accent)"
      >
        <svg class="h-3 w-3 shrink-0" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
          <path v-for="(d, i) in ICON_PATHS[pill.icon]" :key="i" :d="d" />
        </svg>
        <span>{{ pill.label }}</span>
      </div>
    </div>

    <div class="vt-reveal vt-d-1 -mt-4 sm:-mt-16 relative z-10 flex flex-wrap items-baseline justify-center gap-8 sm:gap-12 text-center">
      <div v-for="m in METRICS" :key="m.label">
        <div class="text-[34px] sm:text-[42px] font-semibold leading-none tracking-[-0.04em] tabular-nums text-[#101820]">
          {{ m.value }}
        </div>
        <div class="mt-1.5 text-[13px] font-medium text-[#354B60]">
          {{ m.label }}
        </div>
      </div>
    </div>

    <h2 class="vt-reveal vt-d-2 mt-7 text-center text-[28px] sm:text-[36px] font-semibold leading-[1.15] tracking-[-0.035em] text-[#101820]">
      Basis Korpus Ilmiah Terbuka & Terindeks
    </h2>

    <div class="vt-reveal vt-d-3 mt-6 flex flex-wrap items-center justify-center gap-2.5">
      <span
        v-for="group in SOURCE_GROUPS"
        :key="group.label"
        class="inline-flex items-center gap-2 rounded-lg border border-black/[0.08] bg-white/80 px-3.5 py-2 text-[13px] font-medium text-[#354B60]"
      >
        <svg class="h-3.5 w-3.5 shrink-0 text-[#354B60]" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
          <path v-for="(d, i) in ICON_PATHS[group.icon]" :key="i" :d="d" />
        </svg>
        <span>{{ group.label }}</span>
      </span>
    </div>
  </section>
</template>
