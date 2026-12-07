<script setup lang="ts">
// Tiga kartu metrik kecil interaktif yang bisa diklik untuk memfilter naskah.
defineProps<{ activeFilter?: string; active?: boolean }>();
const emit = defineEmits<{ (e: "select", key: string): void }>();

const items = [
  {
    key: "lex",
    label: "Kecocokan kata",
    value: "10,5%",
    width: "52%",
    bar: "bg-[#B91C1C]",
    track: "bg-black/[0.08]",
    card: "bg-[#F4F5F7] border border-black/[0.06] text-[#101820]",
    sub: "text-[#354B60]",
    tilt: "lg:-rotate-3 lg:translate-y-2",
  },
  {
    key: "sem",
    label: "Kecocokan makna",
    value: "3,8%",
    width: "19%",
    bar: "bg-[#FFEDD5]",
    track: "bg-white/20",
    card: "bg-[#354B60] border border-black/[0.06] text-white",
    sub: "text-white/80",
    tilt: "lg:rotate-2 lg:-translate-y-3",
  },
  {
    key: "sty",
    label: "Pola tulisan AI",
    value: "0,9%",
    width: "5%",
    bar: "bg-[#B45309]",
    track: "bg-[#F4F5F7]",
    card: "bg-white border border-black/[0.06] text-[#101820]",
    sub: "text-[#354B60]",
    tilt: "lg:-rotate-2 lg:translate-y-1",
  },
];
</script>

<template>
  <div class="flex items-end gap-3">
    <div
      v-for="m in items"
      :key="m.label"
      class="group flex-1 rounded-xl p-4 shadow-[0_2px_12px_-4px_rgba(16,24,32,0.06)] lg:w-[168px] lg:flex-none transition-all duration-300 ease-out hover:-translate-y-3 hover:rotate-0 hover:scale-105 hover:shadow-[0_12px_28px_-8px_rgba(16,24,32,0.12)] cursor-pointer"
      :class="[m.card, m.tilt, activeFilter === m.key ? 'ring-2 ring-[#354B60] shadow-[0_8px_20px_-6px_rgba(16,24,32,0.12)] -translate-y-2' : '']"
      @click="emit('select', m.key)"
    >
      <div class="text-[12px] transition-colors" :class="m.sub">{{ m.label }}</div>
      <div class="mt-1 text-[26px] font-semibold tracking-[-0.03em] tabular-nums group-hover:scale-105 transition-transform origin-left">{{ m.value }}</div>
      <div class="mt-3 h-1.5 w-full rounded-full overflow-hidden" :class="m.track">
        <div class="h-1.5 rounded-full transition-all duration-700 ease-out group-hover:opacity-90" :class="m.bar" :style="{ width: active === false ? '0%' : m.width }"></div>
      </div>
    </div>
  </div>
</template>
