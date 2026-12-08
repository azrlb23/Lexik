<script setup lang="ts">
import { ref } from "vue";
import { benefits, compareRows, guideSections, usages } from "./tokenGuideData";

const openIndex = ref<number | null>(null);
const toggle = (idx: number) => (openIndex.value = openIndex.value === idx ? null : idx);
</script>

<template>
  <section class="pt-2 font-sans" aria-labelledby="token-guide-title">
    <div class="grid grid-cols-1 gap-5 lg:grid-cols-12 lg:gap-10">
      <div class="lg:col-span-4">
        <h3 id="token-guide-title" class="text-[19px] font-semibold tracking-[-0.025em] text-[#101820]">
          Cara pakai dan keuntungan token
        </h3>
        <p class="mt-2 max-w-sm text-[14.5px] leading-relaxed text-[#354B60]">
          Ringkasan biaya, manfaat Premium, dan perbedaannya dengan akun Gratis.
        </p>
      </div>

      <div class="space-y-4 lg:col-span-8">
        <div
          v-for="(sec, idx) in guideSections"
          :key="sec.key"
          class="rounded-xl border border-black/[0.05] bg-white shadow-[0_1px_4px_rgba(16,24,32,0.04)] transition-all duration-300 ease-out"
          @mouseenter="openIndex = idx"
          @mouseleave="openIndex = null"
        >
          <button
            type="button"
            class="flex min-h-[60px] w-full cursor-pointer items-center justify-between gap-4 px-6 py-4 text-left focus:outline-none focus-visible:ring-2 focus-visible:ring-[#354B60] focus-visible:rounded-xl"
            :aria-expanded="openIndex === idx"
            :aria-controls="`token-guide-${sec.key}`"
            @click="toggle(idx)"
          >
            <span class="flex items-center gap-3 text-[16px] font-semibold tracking-[-0.02em]" :class="openIndex === idx ? 'text-[#354B60]' : 'text-[#101820]'">
              <span class="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg bg-[#F4F5F7] text-[#354B60]" aria-hidden="true">
                <svg v-if="sec.key === 'benefits'" class="h-4 w-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><path stroke-linecap="round" stroke-linejoin="round" d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z"/></svg>
                <svg v-else-if="sec.key === 'usages'" class="h-4 w-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><path stroke-linecap="round" stroke-linejoin="round" d="M9 7h6m0 10v-3m-3 3h.01M9 17h.01M9 14h.01M12 14h.01M15 11h.01M12 11h.01M9 11h.01M7 21h10a2 2 0 002-2V5a2 2 0 00-2-2H7a2 2 0 00-2 2v14a2 2 0 002 2z"/></svg>
                <svg v-else class="h-4 w-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><path stroke-linecap="round" stroke-linejoin="round" d="M3 6h18M3 12h18M3 18h18"/></svg>
              </span>
              {{ sec.title }}
            </span>
            <svg
              class="h-4 w-4 shrink-0 text-[#354B60] transition-transform duration-300 ease-out"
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
                <li v-for="item in benefits" :key="item.title">
                  <p class="text-[14px] font-semibold text-[#101820]">{{ item.title }}</p>
                  <p class="mt-0.5 text-[13.5px] leading-[1.55] text-[#354B60]">{{ item.desc }}</p>
                </li>
              </ul>
              <div v-else-if="sec.key === 'usages'" class="space-y-4 px-6 pb-6">
                <div v-for="item in usages" :key="item.title">
                  <p class="text-[12.5px] font-semibold text-[#354B60]">{{ item.badge }}</p>
                  <p class="text-[14px] font-semibold text-[#101820]">{{ item.title }}</p>
                  <p class="text-[13.5px] leading-[1.55] text-[#354B60]">{{ item.desc }}</p>
                </div>
              </div>
              <div v-else class="overflow-x-auto px-6 pb-6">
                <table class="w-full min-w-[440px] text-left text-[13.5px]">
                  <thead>
                    <tr class="border-b border-black/[0.05] text-[12.5px] font-semibold text-[#354B60]">
                      <th class="pb-2.5 pr-4">Fasilitas</th>
                      <th class="pb-2.5 pr-4">Gratis</th>
                      <th class="pb-2.5 text-[#354B60]">Premium</th>
                    </tr>
                  </thead>
                  <tbody class="divide-y divide-black/[0.05]">
                    <tr v-for="row in compareRows" :key="row.label">
                      <td class="py-2.5 pr-4 font-medium text-[#101820]">{{ row.label }}</td>
                      <td class="py-2.5 pr-4 text-[#354B60]">{{ row.free }}</td>
                      <td class="py-2.5 font-medium text-[#354B60]">{{ row.premium }}</td>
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
