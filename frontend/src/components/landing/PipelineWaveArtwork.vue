<script setup lang="ts">
defineProps<{ tierId: number }>();

const humanBars = [
  "h-2",
  "h-5",
  "h-3",
  "h-6",
  "h-2",
  "h-4",
  "h-5",
  "h-2.5",
];
</script>

<template>
  <div
    class="relative h-[150px] sm:h-[168px] w-full overflow-hidden rounded-xl border border-black/[0.06] bg-white p-3.5 flex flex-col justify-between"
    aria-hidden="true"
  >
    <template v-if="tierId === 0">
      <div class="flex items-center justify-between gap-2">
        <span class="font-sans text-[10.5px] font-medium text-[#354B60]">Deteksi Leksikal</span>
        <span class="text-[11px] font-semibold text-[#B91C1C]">94% Cocok</span>
      </div>

      <div class="space-y-1.5">
        <div class="rounded-lg border border-black/[0.07] bg-white px-2.5 py-1.5">
          <div class="text-[9.5px] font-semibold uppercase tracking-wider text-[#64748B]">Naskah</div>
          <p class="mt-0.5 truncate text-[10.5px] sm:text-[11px] text-[#101820]">
            Studi ini menerapkan
            <span class="underline decoration-[#EF4444]/60 decoration-2 underline-offset-2 font-medium text-[#101820]">metodologi penelitian kuantitatif modern</span>
            secara terstruktur.
          </p>
        </div>

        <div class="rounded-lg border border-black/[0.07] bg-white px-2.5 py-1.5">
          <div class="text-[9.5px] font-semibold uppercase tracking-wider text-[#64748B]">Sumber</div>
          <p class="mt-0.5 truncate text-[10.5px] sm:text-[11px] text-[#354B60]">
            Rujukan memakai
            <span class="underline decoration-[#EF4444]/60 decoration-2 underline-offset-2 font-medium text-[#101820]">metodologi penelitian kuantitatif modern</span>
            sebagai dasar uji.
          </p>
        </div>
      </div>
    </template>

    <template v-else-if="tierId === 1">
      <div class="flex items-center justify-between gap-2">
        <span class="font-sans text-[10.5px] font-medium text-[#354B60]">Analisis Semantik</span>
        <span class="text-[11px] font-semibold text-[#C2410C]">Makna 86%</span>
      </div>

      <div class="flex flex-col gap-1.5">
        <div class="rounded-lg border border-black/[0.07] bg-white px-2.5 py-1.5 text-[11px] font-medium text-[#101820]">
          Model memproses teks naskah
        </div>

        <div class="flex items-center justify-center">
          <span class="text-[10px] font-medium text-[#C2410C]">Setara secara semantik</span>
        </div>

        <div class="rounded-lg border border-black/[0.07] bg-white px-2.5 py-1.5 text-[11px] font-medium text-[#354B60]">
          Algoritma menganalisis isi dokumen
        </div>
      </div>
    </template>

    <template v-else-if="tierId === 2">
      <div class="flex items-center justify-between gap-2">
        <span class="font-sans text-[10.5px] font-medium text-[#354B60]">Evaluasi Gaya Bahasa</span>
        <span class="text-[11px] font-semibold text-[#A16207]">Pola AI</span>
      </div>

      <div class="space-y-1.5">
        <div class="flex items-center justify-between gap-2 rounded-lg border border-black/[0.07] bg-white px-2.5 py-1.5">
          <span class="text-[10.5px] font-medium text-[#A16207]">Pola AI · Datar</span>
          <div class="flex h-6 items-end gap-1">
            <span
              v-for="idx in 8"
              :key="`ai-${idx}`"
              class="h-3.5 w-1.5 rounded-sm bg-[#EAB308]/80"
            />
          </div>
        </div>

        <div class="flex items-center justify-between gap-2 rounded-lg border border-black/[0.07] bg-white px-2.5 py-1.5">
          <span class="text-[10.5px] font-medium text-[#354B60]">Manusia · Variatif</span>
          <div class="flex h-6 items-end gap-1">
            <span
              v-for="(heightClass, idx) in humanBars"
              :key="`human-${idx}`"
              :class="[heightClass, 'w-1.5 rounded-sm bg-[#354B60]/70']"
            />
          </div>
        </div>
      </div>
    </template>

    <template v-else>
      <div class="flex items-center justify-between gap-2">
        <span class="font-sans text-[10.5px] font-medium text-[#354B60]">Skor Gabungan</span>
        <span class="text-[10px] font-medium text-[#64748B]">50% Kata · 35% Makna · 15% AI</span>
      </div>

      <div class="rounded-lg border border-black/[0.07] bg-white px-3 py-2.5 space-y-2">
        <div class="flex items-center justify-between gap-2 text-[10.5px] text-[#64748B]">
          <span class="truncate line-through decoration-[#94A3B8]">Kalimat berindikasi disalin</span>
          <span class="shrink-0 font-sans text-[9.5px] text-[#94A3B8]">Sebelum</span>
        </div>

        <div class="h-px bg-black/[0.05]" />

        <div class="flex items-center justify-between gap-2">
          <span class="truncate text-[11px] font-medium text-[#101820]">Kalimat orisinal terverifikasi</span>
          <span class="shrink-0 text-[11px] font-semibold text-[#047857]">Diperbaiki</span>
        </div>
      </div>
    </template>
  </div>
</template>
