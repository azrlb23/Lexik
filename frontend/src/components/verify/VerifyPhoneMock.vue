<script setup lang="ts">
// Ilustrasi layar ponsel yang menampilkan hasil verifikasi. Data contoh.
const bars = [
  { label: "Kata", value: "8%", width: "8%", bar: "bg-[#EF4444]" },
  { label: "Makna", value: "14%", width: "14%", bar: "bg-[#F97316]" },
  { label: "Pola AI", value: "20%", width: "20%", bar: "bg-[#EAB308]" },
];
</script>

<template>
  <div
    class="w-[228px] rotate-2 rounded-2xl bg-[#101820] p-[7px] shadow-[0_2px_12px_-4px_rgba(16,24,32,0.06)] lg:[transform:perspective(1200px)_rotateY(-14deg)_rotateZ(3deg)] transition-all duration-500 ease-out hover:rotate-0 hover:scale-105 hover:shadow-2xl animate-card-right cursor-pointer"
    aria-hidden="true"
  >
    <div class="rounded-xl bg-[#F4F5F7] px-4 pb-5 pt-3">
      <div class="mx-auto h-[5px] w-[52px] rounded-full bg-[#101820]"></div>

      <div class="mt-5 flex items-center gap-1.5 text-[11.5px] font-semibold text-[#047857]">
        <svg class="h-4 w-4 animate-pulse" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2.6">
          <path stroke-linecap="round" stroke-linejoin="round" d="M5 13l4 4L19 7" />
        </svg>
        Sertifikat terverifikasi
      </div>

      <div class="mt-4 flex items-center justify-between">
        <div>
          <div class="text-[40px] font-semibold leading-none tracking-[-0.05em] text-[#101820]">88%</div>
          <div class="mt-1 text-[11px] text-[#354B60]">Skor orisinalitas</div>
        </div>
        <svg class="h-[54px] w-[54px] -rotate-90" viewBox="0 0 36 36">
          <circle cx="18" cy="18" r="15.9" fill="none" stroke="#EAECEF" stroke-width="3.6" />
          <circle cx="18" cy="18" r="15.9" fill="none" stroke="#354B60" stroke-width="3.6" stroke-linecap="round" stroke-dasharray="88 100" />
        </svg>
      </div>

      <div class="mt-4 space-y-3 rounded-xl border border-black/[0.06] bg-white p-3.5 shadow-[0_2px_12px_-4px_rgba(16,24,32,0.06)]">
        <div v-for="b in bars" :key="b.label">
          <div class="flex items-baseline justify-between text-[10.5px]">
            <span class="text-[#354B60]">{{ b.label }}</span>
            <span class="font-semibold text-[#101820]">{{ b.value }}</span>
          </div>
          <div class="mt-1 h-1 w-full rounded-full bg-[#F4F5F7]"><div class="h-1 rounded-full" :class="b.bar" :style="{ width: b.width }"></div></div>
        </div>
      </div>

      <div class="mt-4 flex h-9 items-center justify-center rounded-full bg-[#101820] text-[11.5px] font-semibold text-[#F0F5F7]">Bagikan tautan</div>
    </div>
  </div>
</template>
