<script setup lang="ts">
import { onBeforeUnmount, onMounted, ref } from "vue";

const hoverIdx = ref(0);
const isUserHovering = ref(false);
let timer: ReturnType<typeof setInterval> | null = null;

const rows = [
  { text: "Kenaikan harga bahan bakar menyebabkan inflasi meningkat tajam.", mark: "bg-[#FEE2E2]", note: "Sumber web 94%", tag: "Mirip sumber web.", detail: "Kalimat cocok 94% dengan artikel publik.", color: "text-[#DC2626]" },
  { text: "Sebagian besar responden menyatakan puas dengan layanan tersebut.", mark: "bg-[#FFEDD5]", note: "Mirip makna 81%", tag: "Parafrasa semantik.", detail: "81% kemiripan struktur makna terdeteksi.", color: "text-[#EA580C]" },
  { text: "Penting untuk dicatat bahwa era digital membawa banyak perubahan.", mark: "bg-[#FEF3C7]", note: "Pola tulisan AI", tag: "Anomali stilometri.", detail: "Keseragaman ritme pola mesin terdeteksi.", color: "text-[#CA8A04]" },
  { text: "Data dikumpulkan melalui wawancara mendalam dengan sepuluh narasumber.", mark: "bg-[#DCFCE7]", note: "Sudah diperbaiki", tag: "Naskah orisinal.", detail: "Telah diperbaiki lewat parafrase in-place.", color: "text-[#16A34A]" },
];

function onEnterRow(idx: number) {
  isUserHovering.value = true;
  hoverIdx.value = idx;
}

function onLeavePanel() {
  isUserHovering.value = false;
}

onMounted(() => {
  timer = setInterval(() => {
    if (!isUserHovering.value) {
      hoverIdx.value = (hoverIdx.value + 1) % rows.length;
    }
  }, 2800);
});

onBeforeUnmount(() => {
  if (timer) clearInterval(timer);
});
</script>

<template>
  <div class="relative" aria-hidden="true" @mouseleave="onLeavePanel">
    <div class="absolute -top-6 left-1/2 z-10 -translate-x-1/2 w-[calc(100%-1rem)] rounded-xl border border-black/[0.06] bg-white px-4 py-2.5 sm:w-auto sm:whitespace-nowrap text-[12.5px] text-[#101820] shadow-[0_4px_20px_-6px_rgba(16,24,32,0.08)] flex items-center transition-all duration-300">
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
          :class="hoverIdx === idx ? 'bg-[#F4F5F7] scale-[1.01] shadow-sm' : 'even:bg-[#F4F5F7]/50 hover:bg-[#F4F5F7]/75'"
          @mouseenter="onEnterRow(idx)"
        >
          <p class="min-w-0 text-[13px] leading-[1.55] text-[#101820]">
            <span class="rounded px-1 py-0.5 transition-colors" :class="r.mark">{{ r.text }}</span>
          </p>
          <span class="hidden shrink-0 text-[12px] text-[#354B60] sm:block tabular-nums">{{ r.note }}</span>
        </div>
      </div>
    </div>
  </div>
</template>
