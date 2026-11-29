<script setup lang="ts">
defineProps<{ note?: string | null; edited?: number; unverified?: number }>();
</script>

<template>
  <section
    v-if="note || (edited ?? 0) > 0"
    class="rounded-[28px] bg-white px-6 py-5 shadow-[0_12px_32px_-12px_rgba(20,17,28,0.08)]"
    aria-label="Catatan hasil pemeriksaan"
  >
    <h2 class="text-[15px] font-semibold tracking-[-0.01em] text-[#B45309]">Catatan hasil</h2>
    <p v-if="note" class="mt-1.5 text-[14.5px] leading-relaxed text-[#4B4757]">{{ note }}</p>
    <p v-if="(edited ?? 0) > 0" class="mt-1.5 text-[14.5px] leading-relaxed text-[#4B4757]">
      {{ edited }} kalimat diganti lewat Pakai parafrase dan diperiksa ulang terhadap sumber pembanding.
      <template v-if="(unverified ?? 0) > 0">{{ unverified }} di antaranya hanya diperiksa terhadap pembanding internal karena pemindaian web sedang tidak tersedia.</template>
    </p>
  </section>
</template>
