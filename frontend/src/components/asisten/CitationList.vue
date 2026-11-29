<script setup lang="ts">
import { ref } from "vue";
import type { ChatCitation } from "../../services/chatService";

defineProps<{ citations: ChatCitation[] }>();
const open = ref(false);
const linkOf = (c: ChatCitation) => (c.report_id && c.sentence_id ? `/audits/${c.report_id}?sentence=${c.sentence_id}` : null);
</script>

<template>
  <section v-if="citations.length" class="mt-2 max-w-[88%] sm:max-w-[75%]">
    <button
      type="button"
      class="inline-flex min-h-[44px] cursor-pointer items-center gap-1.5 rounded-full px-3.5 text-[12.5px] font-semibold text-[#0F766E] transition-colors hover:bg-[#EBF8F6] focus:outline-none focus-visible:ring-2 focus-visible:ring-[#0F766E]"
      :aria-expanded="open"
      @click="open = !open"
    >
      {{ open ? "Sembunyikan" : "Lihat" }} {{ citations.length }} sumber dari naskah
      <svg class="h-3.5 w-3.5 transition-transform" :class="open ? 'rotate-180' : ''" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" aria-hidden="true"><path stroke-linecap="round" stroke-linejoin="round" d="m6 9 6 6 6-6" /></svg>
    </button>
    <ul v-if="open" class="mt-1 divide-y divide-[#E6ECEB] rounded-[20px] bg-white px-4 py-1 shadow-[0_10px_28px_-16px_rgba(20,17,28,0.12)]">
      <li v-for="c in citations" :key="c.key" class="flex items-start gap-3 py-2.5">
        <span class="mt-0.5 shrink-0 text-[12.5px] font-semibold tabular-nums text-[#0F766E]">[{{ c.key }}]</span>
        <div class="min-w-0 flex-1">
          <p class="text-[13.5px] leading-snug text-[#14111C]">{{ c.excerpt }}</p>
          <p class="mt-0.5 text-[12px] text-[#5E5A6B]">{{ c.document_title }}</p>
        </div>
        <router-link
          v-if="linkOf(c)"
          :to="linkOf(c)!"
          class="inline-flex min-h-[44px] shrink-0 items-center text-[12.5px] font-semibold text-[#0F766E] underline underline-offset-2 focus:outline-none focus-visible:ring-2 focus-visible:ring-[#0F766E]"
        >Buka</router-link>
      </li>
    </ul>
  </section>
</template>
