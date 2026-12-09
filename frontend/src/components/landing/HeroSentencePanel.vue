<script setup lang="ts">
import { ref } from "vue";

const hoverIdx = ref<number | null>(null);

const rows = [
  { text: "Kenaikan harga bahan bakar menyebabkan inflasi meningkat tajam.", mark: "decoration-[#EF4444]/85", note: "Sumber web 94%", tag: "Mirip sumber web.", detail: "Kalimat cocok 94% dengan artikel publik." },
  { text: "Sebagian besar responden menyatakan puas dengan layanan tersebut.", mark: "decoration-[#F97316]/85", note: "Mirip makna 81%", tag: "Parafrasa semantik.", detail: "81% kemiripan struktur makna terdeteksi." },
  { text: "Penting untuk dicatat bahwa era digital membawa banyak perubahan.", mark: "decoration-[#EAB308]/90", note: "Pola tulisan AI", tag: "Anomali stilometri.", detail: "Keseragaman ritme pola mesin terdeteksi." },
  { text: "Data dikumpulkan melalui wawancara mendalam dengan sepuluh narasumber.", mark: "decoration-[#10B981]/85", note: "Sudah diperbaiki", tag: "Naskah orisinal.", detail: "Telah diperbaiki lewat parafrase in-place." },
];
</script>

<template>
  <div class="relative" aria-hidden="true" @mouseleave="hoverIdx = null">
    <div
      v-if="hoverIdx !== null"
      class="absolute -top-6 left-1/2 z-10 -translate-x-1/2 w-[calc(100%-1rem)] rounded-xl border border-black/[0.06] bg-white px-4 py-2.5 sm:w-auto sm:whitespace-nowrap text-[12.5px] text-[#101820] shadow-[0_4px_20px_-6px_rgba(16,24,32,0.08)] flex items-center transition-all duration-300"
    >
      <span class="transition-all duration-200">
        <strong class="font-semibold">{{ rows[hoverIdx].tag }}</strong> {{ rows[hoverIdx].detail }}
      </span>
    </div>

    <div class="rounded-xl border border-black/[0.06] bg-white px-4 pb-4 pt-9 shadow-[0_4px_20px_-6px_rgba(16,24,32,0.08)] transition-all duration-300">
      <div class="flex items-center justify-between px-2 pb-3">
        <span class="text-[14px] font-semibold text-[#101820]">Hasil per kalimat</span>
        <span class="text-[11.5px] font-medium text-[#354B60]">Sorot kalimat</span>
      </div>

      <div class="space-y-1">
        <div
          v-for="(r, idx) in rows"
          :key="r.note"
          class="flex items-center justify-between gap-4 rounded-xl px-3 py-3 text-left transition-all duration-200 cursor-pointer"
          :class="hoverIdx === idx ? 'bg-[#F4F5F7]' : 'bg-transparent'"
          @mouseenter="hoverIdx = idx"
        >
          <p class="min-w-0 text-[13px] leading-[1.55] text-[#101820]">
            <span class="underline decoration-2 underline-offset-[4px]" :class="r.mark">{{ r.text }}</span>
          </p>
          <span class="hidden shrink-0 text-[12px] text-[#354B60] sm:block tabular-nums">{{ r.note }}</span>
        </div>
      </div>
    </div>
  </div>
</template>
