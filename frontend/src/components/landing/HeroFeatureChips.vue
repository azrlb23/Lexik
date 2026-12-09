<script setup lang="ts">
import { ref } from "vue";

type ChipIcon = "file-text" | "search" | "activity" | "pen-line" | "sliders" | "shield-check";

interface FloatingItem {
  icon: ChipIcon;
  title: string;
  desc: string;
  pos: string;
  rot: string;
  anim: string;
  popupPos: string;
  color?: string;
}

const hoveredKey = ref<string | null>(null);

const chips: FloatingItem[] = [
  { icon: "file-text", title: "Cek kata", desc: "Mencocokkan kata dan frasa persis terhadap jutaan rujukan kata demi kata.", pos: "left-[2%] top-[24px]", rot: "-rotate-6", anim: "animate-float-a", popupPos: "left-0 top-full mt-2.5 origin-top-left" },
  { icon: "search", title: "Cek makna", desc: "Mendeteksi kalimat parafrasa yang susunannya diubah tetapi bermakna sama.", pos: "left-[1%] top-[256px]", rot: "rotate-3", anim: "animate-float-b", popupPos: "left-0 bottom-full mb-2.5 origin-bottom-left" },
  { icon: "activity", title: "Teks AI", desc: "Menganalisis ritme tulisan dan pola sintaksis khas keluaran AI.", pos: "right-[6%] top-[44px]", rot: "rotate-6", anim: "animate-float-b", popupPos: "right-0 top-full mt-2.5 origin-top-right" },
  { icon: "pen-line", title: "Parafrase", desc: "Menulis ulang kalimat terindikasi secara langsung dengan opsi gaya formal.", pos: "right-[8%] top-[242px]", rot: "-rotate-3", anim: "animate-float-a", popupPos: "right-0 bottom-full mb-2.5 origin-bottom-right" },
];

const tiles: FloatingItem[] = [
  { icon: "search", title: "Pencarian Rujukan", desc: "Menelusuri sumber web dan korpus akademik secara paralel.", pos: "left-[11%] top-[132px] h-10 w-10", rot: "rotate-12", anim: "animate-float-b", popupPos: "left-0 top-full mt-2.5 origin-top-left", color: "text-[#354B60]" },
  { icon: "sliders", title: "Analisis Gaya Teks", desc: "Mengukur variabilitas panjang kalimat dan keragaman kosakata.", pos: "right-[1%] top-[156px] h-11 w-11", rot: "-rotate-12", anim: "animate-float-a", popupPos: "right-0 top-full mt-2.5 origin-top-right", color: "text-[#7394AC]" },
  { icon: "shield-check", title: "Sertifikat Terverifikasi", desc: "Setiap laporan terbit bersama tautan dan kode QR verifikasi.", pos: "right-[2%] top-[336px] h-9 w-9", rot: "rotate-12", anim: "animate-float-b", popupPos: "right-0 bottom-full mb-2.5 origin-bottom-right", color: "text-[#101820]" },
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
      class="pointer-events-auto absolute"
      :class="[c.pos, hoveredKey === c.title ? 'z-40' : 'z-10']"
      @mouseenter="hoveredKey = c.title"
      @mouseleave="hoveredKey = null"
    >
      <button
        type="button"
        class="flex w-max cursor-pointer items-center gap-2 whitespace-nowrap rounded-full border border-black/[0.08] bg-white/95 px-3.5 py-2 shadow-[0_6px_20px_-8px_rgba(16,24,32,0.12)] transition-transform duration-200"
        :class="[c.rot, c.anim, hoveredKey === c.title ? 'scale-105 !rotate-0 shadow-[0_10px_24px_-6px_rgba(16,24,32,0.14)]' : '']"
        @click="scrollToShowcase"
      >
        <svg class="h-4 w-4 shrink-0 text-[#354B60]" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
          <path v-for="(d, i) in ICON_PATHS[c.icon]" :key="i" :d="d" />
        </svg>
        <span class="text-[12.5px] font-medium text-[#101820]">{{ c.title }}</span>
      </button>
      <Transition name="vt-mac-pop">
        <div
          v-if="hoveredKey === c.title"
          class="pointer-events-none absolute w-[215px] whitespace-normal rounded-xl border border-black/[0.08] bg-white p-3 text-left font-sans shadow-[0_12px_28px_-10px_rgba(16,24,32,0.16)]"
          :class="c.popupPos"
        >
          <p class="text-[11.5px] font-semibold leading-tight text-[#101820]">{{ c.title }}</p>
          <p class="mt-1 text-[11px] leading-snug text-[#4E6173]">{{ c.desc }}</p>
        </div>
      </Transition>
    </div>

    <div
      v-for="t in tiles"
      :key="t.title"
      class="pointer-events-auto absolute"
      :class="[t.pos, hoveredKey === t.title ? 'z-40' : 'z-10']"
      @mouseenter="hoveredKey = t.title"
      @mouseleave="hoveredKey = null"
    >
      <button
        type="button"
        class="flex h-full w-full cursor-pointer items-center justify-center rounded-xl border border-black/[0.08] bg-white/95 shadow-[0_6px_20px_-8px_rgba(16,24,32,0.12)] transition-transform duration-200"
        :class="[t.rot, t.anim, t.color, hoveredKey === t.title ? 'scale-105 !rotate-0 shadow-[0_10px_24px_-6px_rgba(16,24,32,0.14)]' : '']"
        @click="scrollToShowcase"
      >
        <svg class="h-4 w-4 shrink-0" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
          <path v-for="(d, i) in ICON_PATHS[t.icon]" :key="i" :d="d" />
        </svg>
      </button>
      <Transition name="vt-mac-pop">
        <div
          v-if="hoveredKey === t.title"
          class="pointer-events-none absolute w-[215px] whitespace-normal rounded-xl border border-black/[0.08] bg-white p-3 text-left font-sans shadow-[0_12px_28px_-10px_rgba(16,24,32,0.16)]"
          :class="t.popupPos"
        >
          <p class="text-[11.5px] font-semibold leading-tight text-[#101820]">{{ t.title }}</p>
          <p class="mt-1 text-[11px] leading-snug text-[#4E6173]">{{ t.desc }}</p>
        </div>
      </Transition>
    </div>
  </div>
</template>

<style scoped>
.vt-mac-pop-enter-active {
  transition: transform 240ms cubic-bezier(0.22, 1, 0.36, 1), opacity 180ms ease-out;
}
.vt-mac-pop-leave-active {
  transition: transform 190ms cubic-bezier(0.4, 0, 1, 1), opacity 150ms ease-in;
}
.vt-mac-pop-enter-from,
.vt-mac-pop-leave-to {
  opacity: 0;
  transform: scale(0.15);
}
</style>
