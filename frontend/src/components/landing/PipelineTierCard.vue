<script setup lang="ts">
import { computed } from "vue";
import type { VtIconName } from "../common";
import PipelineWaveArtwork from "./PipelineWaveArtwork.vue";

export interface TierItem {
  id: number;
  shortTitle: string;
  title: string;
  description: string;
  weight: string;
  icon: VtIconName;
}

const props = defineProps<{ tier: TierItem; isActive: boolean }>();
defineEmits<{ (e: "select"): void; (e: "deselect"): void }>();

const stepNumber = computed(() => `${String(props.tier.id + 1).padStart(2, "0")}.`);
</script>

<template>
  <button
    type="button"
    @mouseenter="$emit('select')"
    @mouseleave="$emit('deselect')"
    @click="$emit('select')"
    :aria-pressed="isActive"
    class="group w-full cursor-pointer text-left transition-[flex-grow,transform,border-color] duration-300 ease-out"
    :class="isActive
      ? 'md:flex-[1.95] md:h-[460px] rounded-xl border border-[#7394AC]/45 bg-white p-5 sm:p-6 shadow-[0_12px_32px_-12px_rgba(16,24,32,0.12)] flex flex-col justify-between'
      : 'md:flex-[0.88] md:h-[360px] rounded-xl border border-black/[0.06] bg-white p-6 shadow-[0_2px_12px_-4px_rgba(16,24,32,0.06)] flex flex-col justify-between hover:-translate-y-1 hover:border-[#7394AC]/55 hover:shadow-[0_8px_24px_-8px_rgba(16,24,32,0.10)]'"
  >
    <PipelineWaveArtwork v-if="isActive" :tier-id="tier.id" />
    <span
      v-else
      class="text-[42px] font-light leading-none tracking-[-0.04em] text-[#7394AC]/45 transition-colors group-hover:text-[#7394AC]"
    >
      {{ stepNumber }}
    </span>

    <div v-if="isActive" class="mt-6">
      <span class="text-[12px] font-semibold tracking-wide text-[#354B60]">{{ tier.weight }}</span>
      <h3 class="mt-2.5 text-[24px] font-medium leading-[1.15] tracking-[-0.03em] text-[#101820] sm:text-[28px]">
        {{ tier.title }}
      </h3>
      <p class="mt-3 text-[13.5px] leading-[1.6] text-[#354B60]">
        {{ tier.description }}
      </p>
    </div>

    <div v-else class="mt-8">
      <h3 class="text-[15px] font-medium leading-[1.3] text-[#101820]">
        {{ tier.shortTitle }}
      </h3>
    </div>
  </button>
</template>
