<script setup lang="ts">
import { computed } from "vue";
import type { ChatCitation } from "../../services/chatService";
import type { ChatSpan } from "../../utils/formatChat";

const props = defineProps<{ spans: ChatSpan[]; citations?: ChatCitation[] }>();
const TOKEN_RE = /(\[[SH]\d+\])/g;
const byKey = computed(() => new Map((props.citations || []).map((c) => [c.key, c])));
const pieces = computed(() =>
  props.spans.flatMap((s) =>
    s.text.split(TOKEN_RE).filter(Boolean).map((part) => {
      const key = /^\[([SH]\d+)\]$/.exec(part)?.[1];
      return key && byKey.value.has(key) ? { ...s, text: part, cite: byKey.value.get(key)! } : { ...s, cite: undefined };
    }),
  ),
);
const linkOf = (c: ChatCitation) => (c.report_id && c.sentence_id ? `/audits/${c.report_id}?sentence=${c.sentence_id}` : null);
</script>

<template>
  <template v-for="(p, i) in pieces" :key="i">
    <template v-if="p.cite">
      <router-link
        v-if="linkOf(p.cite)"
        :to="linkOf(p.cite)!"
        class="mx-0.5 inline-flex min-h-[28px] items-center rounded px-1 text-[13px] font-semibold text-[#0F766E] underline decoration-[#99D5CC] underline-offset-2 hover:text-[#115E59] focus:outline-none focus-visible:ring-2 focus-visible:ring-[#0F766E]"
        :title="`Buka di ruang kerja: ${p.cite.excerpt}`"
      >{{ p.text }}</router-link>
      <span v-else class="mx-0.5 text-[13px] font-semibold text-[#5E5A6B]" :title="p.cite.excerpt">{{ p.text }}</span>
    </template>
    <strong v-else-if="p.bold" class="font-semibold">{{ p.text }}</strong>
    <em v-else-if="p.italic">{{ p.text }}</em>
    <code v-else-if="p.code" class="rounded bg-white/80 px-1.5 py-0.5 font-mono text-[13.5px] text-[#0F766E]">{{ p.text }}</code>
    <template v-else>{{ p.text }}</template>
  </template>
</template>
