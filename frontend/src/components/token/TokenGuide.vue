<script setup lang="ts">
import { ref } from "vue";
import { benefits, compareRows, guideSections, usages } from "./tokenGuideData";

const openIndex = ref<number | null>(0);
const toggle = (idx: number) => (openIndex.value = openIndex.value === idx ? null : idx);
</script>

<template>
  <section class="pt-2 font-sans" aria-labelledby="token-guide-title">
    <div class="grid grid-cols-1 gap-5 lg:grid-cols-12 lg:gap-10">
      <div class="lg:col-span-4">
        <h3 id="token-guide-title" class="text-[19px] font-semibold tracking-[-0.025em] text-[#14111C]">
          Cara pakai dan keuntungan token
        </h3>
        <p class="mt-2 max-w-sm text-[14.5px] leading-relaxed text-[#5E5A6B]">
          Ringkasan biaya, manfaat Premium, dan perbedaannya dengan akun Gratis.
        </p>
      </div>

      <div class="space-y-4 lg:col-span-8">
        <div
          v-for="(sec, idx) in guideSections"
          :key="sec.key"
          class="rounded-[28px] border border-white/80 backdrop-blur-sm transition-all duration-300 ease-out"
          :class="openIndex === idx
            ? 'bg-white shadow-[0_16px_36px_-12px_rgba(20,17,28,0.12)]'
            : 'bg-white/85 shadow-[0_12px_32px_-12px_rgba(20,17,28,0.08)] hover:bg-white'"
          @mouseenter="openIndex = idx"
        >
          <button
            type="button"
            class="flex min-h-[60px] w-full cursor-pointer items-center justify-between gap-4 px-6 py-4 text-left focus:outline-none focus-visible:ring-2 focus-visible:ring-[#0F766E] focus-visible:rounded-[28px]"
            :aria-expanded="openIndex === idx"
            :aria-controls="`token-guide-${sec.key}`"
            @click="toggle(idx)"
          >
            <span class="text-[17px] font-semibold tracking-[-0.02em]" :class="openIndex === idx ? 'text-[#0F766E]' : 'text-[#14111C]'">{{ sec.title }}</span>
            <svg
              class="h-4 w-4 shrink-0 text-[#0F766E] transition-transform duration-300 ease-out"
              :class="openIndex === idx ? 'rotate-45' : ''"
              viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"
            >
              <path stroke-linecap="round" stroke-linejoin="round" d="M12 5v14M5 12h14" />
            </svg>
          </button>
          <div
            :id="`token-guide-${sec.key}`"
            class="grid transition-[grid-template-rows,opacity] duration-300 ease-out"
            :class="openIndex === idx ? 'grid-rows-[1fr] opacity-100' : 'grid-rows-[0fr] opacity-0'"
          >
            <div class="overflow-hidden">
              <ul v-if="sec.key === 'benefits'" class="grid gap-4 px-6 pb-6 sm:grid-cols-2">
                <li v-for="item in benefits" :key="item.title" class="flex gap-2.5">
                  <svg class="mt-0.5 h-4 w-4 shrink-0 text-[#0F766E]" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" aria-hidden="true">
                    <path stroke-linecap="round" stroke-linejoin="round" d="m5 13 4 4L19 7" />
                  </svg>
                  <div>
                    <p class="text-[14px] font-semibold text-[#14111C]">{{ item.title }}</p>
                    <p class="text-[13.5px] leading-[1.55] text-[#4B4757]">{{ item.desc }}</p>
                  </div>
                </li>
              </ul>
              <div v-else-if="sec.key === 'usages'" class="space-y-4 px-6 pb-6">
                <div v-for="item in usages" :key="item.title">
                  <p class="text-[12.5px] font-semibold text-[#0F766E]">{{ item.badge }}</p>
                  <p class="text-[14px] font-semibold text-[#14111C]">{{ item.title }}</p>
                  <p class="text-[13.5px] leading-[1.55] text-[#4B4757]">{{ item.desc }}</p>
                </div>
              </div>
              <div v-else class="overflow-x-auto px-6 pb-6">
                <table class="w-full min-w-[440px] text-left text-[13.5px]">
                  <thead>
                    <tr class="border-b border-[#E6ECEB] text-[12.5px] font-semibold text-[#5E5A6B]">
                      <th class="pb-2.5 pr-4">Fasilitas</th>
                      <th class="pb-2.5 pr-4">Gratis</th>
                      <th class="pb-2.5 text-[#0F766E]">Premium</th>
                    </tr>
                  </thead>
                  <tbody class="divide-y divide-[#E6ECEB]">
                    <tr v-for="row in compareRows" :key="row.label">
                      <td class="py-2.5 pr-4 font-medium text-[#14111C]">{{ row.label }}</td>
                      <td class="py-2.5 pr-4 text-[#4B4757]">{{ row.free }}</td>
                      <td class="py-2.5 font-medium text-[#0F766E]">{{ row.premium }}</td>
                    </tr>
                  </tbody>
                </table>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  </section>
</template>
