<script setup lang="ts">
type ChipIcon = "file-text" | "search" | "activity" | "pen-line" | "sliders" | "shield-check";

const chips: Array<{ title: string; pos: string; anim: string; icon: ChipIcon }> = [
  { title: "Cek kata", pos: "left-[2%] top-[24px] -rotate-6", anim: "animate-float-a", icon: "file-text" },
  { title: "Cek makna", pos: "left-[1%] top-[256px] rotate-3", anim: "animate-float-b", icon: "search" },
  { title: "Teks AI", pos: "right-[6%] top-[44px] rotate-6", anim: "animate-float-b", icon: "activity" },
  { title: "Parafrase", pos: "right-[8%] top-[242px] -rotate-3", anim: "animate-float-a", icon: "pen-line" },
];

const tiles: Array<{ icon: ChipIcon; cls: string }> = [
  { icon: "search", cls: "left-[11%] top-[132px] h-10 w-10 rounded-xl rotate-12 animate-float-b text-[#354B60]" },
  { icon: "sliders", cls: "right-[1%] top-[156px] h-11 w-11 rounded-xl -rotate-12 animate-float-a text-[#7394AC]" },
  { icon: "shield-check", cls: "right-[2%] top-[336px] h-9 w-9 rounded-xl rotate-12 animate-float-b text-[#101820]" },
];

const ICON_PATHS: Record<ChipIcon, string[]> = {
  "file-text": ["M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z", "M14 2v6h6", "M16 13H8", "M16 17H8", "M10 9H8"],
  search: ["M11 3a8 8 0 1 0 0 16 8 8 0 0 0 0-16z", "M21 21l-4.3-4.3"],
  activity: ["M22 12h-4l-3 9L9 3l-3 9H2"],
  "pen-line": ["M12 20h9", "M16.5 3.5a2.12 2.12 0 0 1 3 3L7 19l-4 1 1-4Z"],
  sliders: ["M21 4h-7", "M10 4H3", "M21 12h-9", "M8 12H3", "M21 20h-5", "M12 20H3", "M14 2v4", "M8 10v4", "M16 18v4"],
  "shield-check": ["M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z", "M9 12l2 2 4-4"],
};

function scrollToShowcase() {
  document.getElementById("laporan-diagnostik")?.scrollIntoView({ behavior: "smooth" });
}
</script>

<template>
  <div class="pointer-events-none hidden xl:block" aria-hidden="true">
    <div
      v-for="c in chips"
      :key="c.title"
      class="pointer-events-auto absolute flex w-max cursor-pointer items-center gap-2 whitespace-nowrap rounded-full border border-black/[0.08] bg-white/95 px-3.5 py-2 shadow-[0_6px_20px_-8px_rgba(16,24,32,0.12)] transition-all duration-300 hover:scale-105 hover:-translate-y-1 hover:rotate-0 hover:shadow-[0_10px_24px_-6px_rgba(16,24,32,0.14)]"
      :class="[c.pos, c.anim]"
      @click="scrollToShowcase"
    >
      <svg class="h-4 w-4 shrink-0 text-[#354B60]" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
        <path v-for="(d, i) in ICON_PATHS[c.icon]" :key="i" :d="d" />
      </svg>
      <span class="text-[12.5px] font-medium text-[#101820]">{{ c.title }}</span>
    </div>
    <div
      v-for="(t, i) in tiles"
      :key="`${t.icon}-${i}`"
      class="pointer-events-auto absolute flex cursor-pointer items-center justify-center border border-black/[0.08] bg-white/95 shadow-[0_6px_20px_-8px_rgba(16,24,32,0.12)] transition-all duration-300 hover:scale-105 hover:-translate-y-1 hover:rotate-0 hover:shadow-[0_10px_24px_-6px_rgba(16,24,32,0.14)]"
      :class="t.cls"
      @click="scrollToShowcase"
    >
      <svg class="h-4 w-4 shrink-0" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
        <path v-for="(d, i) in ICON_PATHS[t.icon]" :key="i" :d="d" />
      </svg>
    </div>
  </div>
</template>
