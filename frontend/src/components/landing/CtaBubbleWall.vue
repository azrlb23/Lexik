<script setup lang="ts">
interface ConcernItem {
  text: string;
  wrapClass: string;
  cardClass: string;
}

const concerns: ConcernItem[] = [
  { text: "Skripsi sudah jadi, tapi takut skor kemiripannya tinggi saat diperiksa.", wrapClass: "flex", cardClass: "-rotate-2 bg-white" },
  { text: "Sudah parafrase manual berkali-kali, tapi kalimatnya malah jadi aneh dan kaku.", wrapClass: "flex md:justify-end md:mt-6", cardClass: "rotate-2 bg-[#EBF8F6]" },
  { text: "Bingung kalimat mana yang terdeteksi AI dan mana yang perlu diperbaiki dulu.", wrapClass: "flex md:ml-10", cardClass: "rotate-1 bg-[#EBF8F6]" },
  { text: "Takut naskah tersimpan di database publik kalau memeriksa di situs sembarangan.", wrapClass: "flex md:justify-end md:mr-8", cardClass: "-rotate-2 bg-white" },
  { text: "Butuh laporan yang jelas per kalimat untuk bahan revisi dan bimbingan.", wrapClass: "hidden md:flex md:ml-4 opacity-70", cardClass: "-rotate-2 bg-white" },
  { text: "Ingin bantuan merapikan kalimat tanpa mengubah makna asli tulisan.", wrapClass: "hidden md:flex md:justify-end md:mt-4 opacity-65", cardClass: "rotate-2 bg-[#EBF8F6]" },
];
</script>

<template>
  <div class="cta-bubble-fade">
    <div class="mx-auto grid max-w-[920px] grid-cols-1 items-start gap-x-8 gap-y-5 md:grid-cols-2">
      <div v-for="item in concerns" :key="item.text" :class="item.wrapClass">
        <p
          class="max-w-[420px] rounded-[22px] px-5 py-4 text-left text-[14px] leading-[1.55] text-[#2B2438] shadow-lift transition-transform duration-200 hover:-translate-y-0.5 hover:rotate-0"
          :class="item.cardClass"
        >
          {{ item.text }}
        </p>
      </div>
    </div>
  </div>
</template>

<style scoped>
@media (min-width: 768px) {
  .cta-bubble-fade {
    -webkit-mask-image: linear-gradient(180deg, #000 0%, #000 64%, transparent 100%);
    mask-image: linear-gradient(180deg, #000 0%, #000 64%, transparent 100%);
  }
}
</style>
