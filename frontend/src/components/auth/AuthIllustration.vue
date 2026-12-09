<script setup lang="ts">
import { ref } from "vue";
import VeriTextLogo from "../common/VeriTextLogo.vue";

type ChipIcon = "layers" | "database" | "file-text" | "shield-check";

interface AuthChip {
  icon: ChipIcon;
  title: string;
  desc: string;
  pos: string;
  rot: string;
  anim: string;
  popupPos: string;
  accent?: boolean;
}

const hoveredKey = ref<string | null>(null);

const chips: AuthChip[] = [
  { icon: "layers", title: "Tiga lapis pemeriksaan", desc: "Pemeriksaan leksikal, semantik, dan pola penulisan AI secara terpadu.", pos: "left-[6%] top-[18%]", rot: "-rotate-6", anim: "animate-float-a", popupPos: "left-0 top-full mt-2.5 origin-top-left" },
  { icon: "database", title: "100.8K+ Dokumen Korpus", desc: "Terhubung ke OpenAlex, DOAJ, Crossref, arXiv, Wikipedia, dan Europe PMC.", pos: "right-[8%] top-[18%]", rot: "rotate-3", anim: "animate-float-b", popupPos: "right-0 top-full mt-2.5 origin-top-right", accent: true },
  { icon: "file-text", title: "Laporan per kalimat", desc: "Setiap kalimat ditandai jelas lengkap dengan sumber rujukan dan tingkat kemiripan.", pos: "right-[6%] top-[62%]", rot: "-rotate-3", anim: "animate-float-b", popupPos: "right-0 bottom-full mb-2.5 origin-bottom-right" },
  { icon: "shield-check", title: "Parafrase & Sertifikat QR", desc: "Hasil audit dilengkapi parafrase in-place dan kode QR verifikasi resmi.", pos: "left-[10%] bottom-[18%]", rot: "rotate-2", anim: "animate-float-a", popupPos: "left-0 bottom-full mb-2.5 origin-bottom-left" },
];

const ICON_PATHS: Record<ChipIcon, string[]> = {
  layers: ["M12 2L2 7l10 5 10-5-10-5z", "M2 17l10 5 10-5", "M2 12l10 5 10-5"],
  database: ["M12 3c-4.4 0-8 1.3-8 3s3.6 3 8 3 8-1.3 8-3-3.6-3-8-3z", "M4 6v6c0 1.7 3.6 3 8 3s8-1.3 8-3V6", "M4 12v6c0 1.7 3.6 3 8 3s8-1.3 8-3v-6"],
  "file-text": ["M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z", "M14 2v6h6", "M16 13H8", "M16 17H8", "M10 9H8"],
  "shield-check": ["M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z", "M9 12l2 2 4-4"],
};
</script>

<template>
  <div class="pointer-events-none relative flex h-full w-full items-center justify-center overflow-visible" aria-hidden="true">
    <div class="relative z-20 text-center">
      <VeriTextLogo :size="52" :show-wordmark="false" class="mb-4 justify-center" />
      <div class="text-[clamp(48px,5.5vw,76px)] font-bold leading-none tracking-[-0.05em] text-[#101820]">
        lexik
      </div>
      <p class="pointer-events-auto mx-auto mt-5 max-w-[330px] select-text text-[14.5px] font-medium leading-[1.6] text-[#101820]">
        Periksa orisinalitas naskah, <span class="font-semibold text-[#354B60]">kalimat demi kalimat.</span>
      </p>
    </div>

    <div
      v-for="c in chips"
      :key="c.title"
      class="pointer-events-auto absolute"
      :class="[c.pos, hoveredKey === c.title ? 'z-30' : 'z-10']"
      @mouseenter="hoveredKey = c.title"
      @mouseleave="hoveredKey = null"
    >
      <div
        class="flex w-max cursor-default items-center gap-2 whitespace-nowrap rounded-full border px-3.5 py-2 shadow-[0_6px_20px_-8px_rgba(16,24,32,0.12)] transition-transform duration-200"
        :class="[
          c.rot,
          c.anim,
          c.accent ? 'border-[#047857]/20 bg-[#ECFDF5] text-[#047857]' : 'border-black/[0.08] bg-white/95 text-[#101820]',
          hoveredKey === c.title ? 'scale-105 !rotate-0 shadow-[0_10px_24px_-6px_rgba(16,24,32,0.14)]' : '',
        ]"
      >
        <svg class="h-4 w-4 shrink-0" :class="c.accent ? 'text-[#047857]' : 'text-[#354B60]'" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
          <path v-for="(d, i) in ICON_PATHS[c.icon]" :key="i" :d="d" />
        </svg>
        <span class="text-[12.5px] font-medium">{{ c.title }}</span>
      </div>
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
