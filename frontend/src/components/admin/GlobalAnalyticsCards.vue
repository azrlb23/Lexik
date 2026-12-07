<script setup lang="ts">
defineProps<{
  data: { total_documents: number; avg_similarity: number; total_revenue: number; active_users: number };
  loading?: boolean;
}>();

const num = (n: number) => (n || 0).toLocaleString("id-ID");
const rupiah = (n: number) => `Rp ${(n || 0).toLocaleString("id-ID")}`;
</script>

<template>
  <section class="grid grid-cols-2 gap-x-6 gap-y-9 rounded-xl border border-black/[0.06] bg-white p-7 shadow-[0_2px_12px_-4px_rgba(16,24,32,0.06)] sm:p-10 lg:grid-cols-4" aria-label="Angka utama" :aria-busy="loading">
    <div>
      <div v-if="loading" class="h-11 w-24 animate-pulse rounded-lg bg-[#EAECEF] sm:h-13" />
      <p v-else class="text-[40px] font-semibold leading-none tracking-[-0.05em] tabular-nums text-[#101820] sm:text-[52px]">{{ num(data.total_documents) }}</p>
      <p class="mt-3 text-[14px] text-[#354B60]">naskah diperiksa</p>
    </div>
    <div>
      <div v-if="loading" class="h-11 w-24 animate-pulse rounded-lg bg-[#EAECEF] sm:h-13" />
      <p v-else class="text-[40px] font-semibold leading-none tracking-[-0.05em] tabular-nums text-[#101820] sm:text-[52px]">{{ (data.avg_similarity || 0).toFixed(1).replace(".", ",") + "%" }}</p>
      <p class="mt-3 text-[14px] text-[#354B60]">rata-rata kemiripan</p>
    </div>
    <div>
      <div v-if="loading" class="h-11 w-20 animate-pulse rounded-lg bg-[#EAECEF] sm:h-13" />
      <p v-else class="text-[40px] font-semibold leading-none tracking-[-0.05em] tabular-nums text-[#101820] sm:text-[52px]">{{ num(data.active_users) }}</p>
      <p class="mt-3 text-[14px] text-[#354B60]">pengguna aktif</p>
    </div>
    <div>
      <div v-if="loading" class="h-9 w-36 animate-pulse rounded-lg bg-[#EAECEF] sm:h-10" />
      <p v-else class="text-[28px] font-semibold leading-[1.15] tracking-[-0.04em] tabular-nums text-[#354B60] sm:text-[34px]">{{ rupiah(data.total_revenue) }}</p>
      <p class="mt-3 text-[14px] text-[#354B60]">pendapatan</p>
    </div>
  </section>
</template>
