<script setup lang="ts">
import type { ChatReference } from "../../services/chatService";

defineProps<{ references: ChatReference[]; busyLine: string | null }>();
const emit = defineEmits<{ (e: "remove", line: string): void }>();
const label = (s: ChatReference["status"]) => (s === "VERIFIED" ? "Terverifikasi" : s === "UNKNOWN" ? "Belum bisa dicek" : "Belum terverifikasi");
const tone = (s: ChatReference["status"]) => (s === "VERIFIED" ? "text-[#047857]" : s === "UNKNOWN" ? "text-[#5E5A6B]" : "text-[#B45309]");
</script>

<template>
  <section v-if="references.length" class="mt-3 max-w-[88%] rounded-[20px] bg-white px-4 py-3 shadow-[0_10px_28px_-16px_rgba(20,17,28,0.12)] sm:max-w-[75%]" aria-label="Status rujukan pada jawaban">
    <h4 class="text-[13.5px] font-semibold text-[#14111C]">Status rujukan pada jawaban</h4>
    <ul class="mt-2 divide-y divide-[#E6ECEB]">
      <li v-for="r in references" :key="r.line" class="flex flex-col gap-1.5 py-2.5 sm:flex-row sm:items-start sm:justify-between sm:gap-4">
        <div class="min-w-0">
          <p class="line-clamp-2 text-[13.5px] leading-snug text-[#4B4757]">{{ r.text }}</p>
          <p class="mt-0.5 text-[12.5px] font-semibold" :class="tone(r.status)">
            {{ label(r.status) }}
            <a v-if="r.url" :href="r.url" target="_blank" rel="noopener noreferrer" class="ml-1 font-medium text-[#0F766E] underline underline-offset-2">lihat sumber</a>
          </p>
        </div>
        <button
          v-if="r.status !== 'VERIFIED'"
          type="button"
          :disabled="busyLine === r.line"
          class="vt-btn-light inline-flex h-11 shrink-0 cursor-pointer items-center rounded-full px-4 text-[13px] font-semibold text-[#B91C1C] focus:outline-none focus-visible:ring-2 focus-visible:ring-[#0F766E] disabled:opacity-50"
          @click="emit('remove', r.line)"
        >{{ busyLine === r.line ? "Menghapus..." : "Hapus dari jawaban" }}</button>
      </li>
    </ul>
  </section>
</template>
