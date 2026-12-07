<script setup lang="ts">
// Temuan kunci sebagai tipografi besar dengan interaksi taktil halus.
const findings = [
  { value: "12", unit: "kalimat identik", text: "Penggalan yang sama persis dengan dokumen arsip internal 2023." },
  { value: "4", unit: "kalimat parafrasa", text: "Susunannya diubah, tetapi maknanya tetap sangat dekat dengan sumber." },
  { value: "0,9%", unit: "pola mesin", text: "Variasi panjang kalimat dan kosakata menunjukkan tulisan manusia." },
];
</script>

<template>
  <div class="grid gap-10 md:grid-cols-3 md:gap-6 lg:block lg:space-y-12">
    <div
      v-for="(f, idx) in findings"
      :key="f.unit"
      class="vt-reveal-left group cursor-default rounded-xl p-2 transition-all duration-300 hover:bg-[#F4F5F7]"
      :style="{ '--vt-d': `${100 + idx * 90}ms` }"
    >
      <div class="flex items-baseline gap-3">
        <span class="text-[64px] font-semibold leading-none tracking-[-0.055em] text-[#101820] md:text-[56px] lg:text-[76px] transition-transform duration-300 group-hover:scale-105 origin-left tabular-nums">
          {{ f.value }}
        </span>
        <span class="text-[20px] leading-none text-[#101820]">{{ f.unit }}</span>
      </div>
      <p class="mt-3 max-w-[300px] text-[15px] leading-[1.65] text-[#354B60] transition-colors group-hover:text-[#101820]">
        {{ f.text }}
      </p>
    </div>
  </div>
</template>
