<script setup lang="ts">
defineProps<{
  balance: number;
  total: number;
  done: number;
  average: number | null;
  role?: string;
}>();
</script>

<template>
  <section class="vt-reveal flex flex-col gap-6 rounded-xl border border-black/[0.05] bg-white p-6 shadow-[0_2px_12px_-4px_rgba(16,24,32,0.06)] lg:flex-row lg:items-center lg:justify-between sm:p-7" aria-label="Ringkasan akun">
    <div>
      <p class="text-[13.5px] font-medium text-[#354B60]">
        Saldo token &middot; <span class="font-semibold">Paket {{ (role || "FREE").toUpperCase() === "PREMIUM" ? "Premium" : "Gratis" }}</span>
      </p>
      <p class="mt-2 text-[52px] font-semibold leading-none tracking-[-0.06em] tabular-nums text-[#101820] sm:text-[60px]">
        {{ balance }}<span class="ml-2 text-[22px] font-medium tracking-[-0.03em] text-[#354B60] sm:text-[24px]">token</span>
      </p>
      <div class="mt-5 flex flex-wrap items-center gap-3">
        <router-link
          to="/periksa"
          class="inline-flex h-11 cursor-pointer items-center justify-center rounded-full bg-[#101820] px-7 text-[14.5px] font-semibold text-[#F0F5F7] shadow-[0_10px_24px_-8px_rgba(16,24,32,0.28)] transition-colors duration-200 hover:bg-[#354B60] focus:outline-none focus-visible:ring-2 focus-visible:ring-[#354B60] focus-visible:ring-offset-2"
        >Periksa naskah</router-link>
        <router-link
          to="/billing"
          class="inline-flex h-11 cursor-pointer items-center justify-center rounded-full border-0 bg-[#F4F5F7] px-6 text-[14.5px] font-semibold text-[#101820] transition-colors duration-200 hover:bg-[#EAECEF] focus:outline-none focus-visible:ring-2 focus-visible:ring-[#354B60]"
        >Tambah token</router-link>
      </div>
    </div>

    <div class="grid grid-cols-3 gap-6 border-t border-black/[0.05] pt-5 lg:border-l lg:border-t-0 lg:pl-8 lg:pt-0">
      <div>
        <p class="text-[32px] font-semibold leading-none tracking-[-0.05em] tabular-nums text-[#101820] sm:text-[36px]">{{ total }}</p>
        <p class="mt-2 text-[13.5px] text-[#354B60]">pemeriksaan</p>
      </div>
      <div>
        <p class="text-[32px] font-semibold leading-none tracking-[-0.05em] tabular-nums text-[#101820] sm:text-[36px]">{{ done }}</p>
        <p class="mt-2 text-[13.5px] text-[#354B60]">selesai</p>
      </div>
      <div>
        <p class="text-[32px] font-semibold leading-none tracking-[-0.05em] tabular-nums text-[#101820] sm:text-[36px]">{{ average === null ? "-" : average.toFixed(0) + "%" }}</p>
        <p class="mt-2 text-[13.5px] text-[#354B60]">rata-rata kemiripan</p>
      </div>
    </div>
  </section>
</template>
