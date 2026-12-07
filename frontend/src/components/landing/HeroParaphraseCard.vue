<script setup lang="ts">
import { ref } from "vue";

// Interaktif: pilihan gaya parafrase bisa diklik secara langsung.
const activeStyle = ref("Formal");
const options = [
  { style: "Formal", text: "Lonjakan harga bahan bakar mendorong inflasi naik signifikan." },
  { style: "Ringkas", text: "Harga bahan bakar naik, inflasi ikut melonjak." },
  { style: "Analitis", text: "Inflasi meningkat tajam seiring naiknya biaya energi." },
];
</script>

<template>
  <div
    class="w-[306px] rounded-xl border border-black/[0.06] bg-white p-5 shadow-[0_4px_20px_-6px_rgba(16,24,32,0.08)] origin-left [transform:perspective(1200px)_rotateY(-24deg)_rotateZ(5deg)] transition-all duration-500 ease-out hover:[transform:perspective(1200px)_rotateY(-8deg)_rotateZ(2deg)_translateY(-8px)] hover:shadow-[0_12px_28px_-8px_rgba(16,24,32,0.14)] animate-card-right cursor-default"
    aria-hidden="true"
  >
    <div class="flex items-center justify-between">
      <div class="text-[14px] font-semibold text-[#101820]">Parafrase kalimat</div>
      <div class="text-[11.5px] font-medium text-[#354B60]">Klik gaya</div>
    </div>

    <p class="mt-4 text-[12.5px] leading-[1.65] text-[#101820]">
      <span class="rounded bg-[#DCFCE7] px-1.5 py-0.5 font-medium text-[#047857] transition-all duration-300">
        {{ options.find((o) => o.style === activeStyle)?.text }}
      </span>
    </p>

    <div class="mt-4 space-y-2">
      <div
        v-for="o in options"
        :key="o.style"
        class="rounded-xl border px-3.5 py-2.5 cursor-pointer transition-all duration-200"
        :class="activeStyle === o.style ? 'border-[#7394AC]/45 bg-[#F4F5F7] shadow-sm scale-[1.02]' : 'border-transparent bg-[#F4F5F7]/60 hover:bg-[#F4F5F7]'"
        @click="activeStyle = o.style"
      >
        <div class="flex items-center justify-between">
          <span class="text-[12px] font-semibold text-[#101820]">{{ o.style }}</span>
          <span v-if="activeStyle === o.style" class="rounded-full bg-[#101820] px-3 py-0.5 text-[10.5px] font-semibold text-white shadow-sm transition-all">
            Aktif
          </span>
        </div>
        <p class="mt-1 text-[11.5px] leading-[1.5] text-[#354B60]">{{ o.text }}</p>
      </div>
    </div>
  </div>
</template>
