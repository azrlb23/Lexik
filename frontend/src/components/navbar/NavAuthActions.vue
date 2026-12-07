<script setup lang="ts">
import { onBeforeUnmount, onMounted, ref } from "vue";

interface LinkItem { name: string; to: string }
defineProps<{ isGuest: boolean; isAdmin: boolean; name: string; email?: string; role?: string; balance: number; menuLinks: LinkItem[] }>();
defineEmits<{ (e: "logout"): void }>();

const open = ref(false);
const root = ref<HTMLElement | null>(null);
const onDoc = (e: MouseEvent) => { if (root.value && !root.value.contains(e.target as Node)) open.value = false; };
const onKey = (e: KeyboardEvent) => { if (e.key === "Escape") open.value = false; };
onMounted(() => { document.addEventListener("click", onDoc); document.addEventListener("keydown", onKey); });
onBeforeUnmount(() => { document.removeEventListener("click", onDoc); document.removeEventListener("keydown", onKey); });
</script>

<template>
  <div class="flex items-center gap-2">
    <template v-if="isGuest">
      <router-link to="/login" aria-label="Masuk" title="Masuk" class="inline-flex h-9 w-9 cursor-pointer items-center justify-center rounded-full text-[#354B60] transition-colors hover:bg-[#F4F5F7] hover:text-[#101820] focus:outline-none focus-visible:ring-2 focus-visible:ring-[#354B60]">
        <svg class="h-4 w-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M15 3h4a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2h-4" /><polyline points="10 17 15 12 10 7" /><line x1="15" y1="12" x2="3" y2="12" /></svg>
      </router-link>
      <router-link to="/register" aria-label="Daftar" title="Daftar" class="inline-flex h-9 w-9 cursor-pointer items-center justify-center rounded-full bg-[#101820] text-white transition-colors hover:bg-[#354B60] focus:outline-none focus-visible:ring-2 focus-visible:ring-[#354B60]">
        <svg class="h-4 w-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M16 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2" /><circle cx="8.5" cy="7" r="4" /><line x1="20" y1="8" x2="20" y2="14" /><line x1="23" y1="11" x2="17" y2="11" /></svg>
      </router-link>
    </template>
    <template v-else>
      <div ref="root" class="relative">
        <button
          type="button"
          class="flex h-9 cursor-pointer items-center gap-1.5 px-2 text-[#101820] transition-colors hover:text-[#354B60] focus:outline-none focus-visible:ring-2 focus-visible:ring-[#354B60]"
          aria-haspopup="menu"
          :aria-expanded="open"
          @click="open = !open"
        >
          <span class="max-w-[110px] truncate text-[13.5px] font-medium text-[#101820]">{{ name.split(' ')[0] }}</span>
          <svg class="h-3.5 w-3.5 text-[#354B60] transition-transform duration-200" :class="open ? 'rotate-180' : ''" fill="none" viewBox="0 0 24 24" stroke-width="2" stroke="currentColor">
            <path stroke-linecap="round" stroke-linejoin="round" d="M19.5 8.25l-7.5 7.5-7.5-7.5" />
          </svg>
        </button>

        <div v-if="open" role="menu" class="absolute right-0 top-full mt-1.5 w-56 rounded-xl border border-black/[0.06] bg-white p-1.5 shadow-[0_12px_32px_-8px_rgba(16,24,32,0.14)]">
          <div class="border-b border-black/[0.06] px-2.5 py-2">
            <div class="truncate text-[13.5px] font-semibold text-[#101820]">{{ name }}</div>
            <div v-if="email" class="truncate text-[11.5px] text-[#354B60]">{{ email }}</div>
          </div>

          <div class="space-y-0.5 py-1">
            <router-link
              v-for="l in menuLinks"
              :key="l.to"
              :to="l.to"
              role="menuitem"
              class="flex h-8 cursor-pointer items-center gap-2 rounded-lg px-2.5 text-[13px] font-medium text-[#101820] transition-colors hover:bg-[#F4F5F7] focus:outline-none"
              @click="open = false"
            >
              <svg v-if="l.to === '/akun'" class="h-3.5 w-3.5 shrink-0 text-[#354B60]" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75"><path stroke-linecap="round" stroke-linejoin="round" d="M15.75 6a3.75 3.75 0 1 1-7.5 0 3.75 3.75 0 0 1 7.5 0ZM4.5 20.118a7.5 7.5 0 0 1 15 0A17.933 17.933 0 0 1 12 21.75c-2.676 0-5.216-.584-7.5-1.632Z" /></svg>
              <svg v-else class="h-3.5 w-3.5 shrink-0 text-[#354B60]" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75"><path stroke-linecap="round" stroke-linejoin="round" d="M9 12.75 11.25 15 15 9.75m-3-7.036A11.959 11.959 0 0 1 3.598 6 11.99 11.99 0 0 0 3 9.749c0 5.592 3.824 10.29 9 11.623 5.176-1.332 9-6.03 9-11.622 0-1.31-.21-2.571-.598-3.751h-.152c-3.196 0-6.1-1.248-8.25-3.285Z" /></svg>
              <span>{{ l.name }}</span>
            </router-link>

            <router-link
              v-if="!isAdmin"
              to="/billing"
              role="menuitem"
              class="flex h-8 cursor-pointer items-center justify-between gap-2 rounded-lg px-2.5 text-[13px] font-medium text-[#101820] transition-colors hover:bg-[#F4F5F7] focus:outline-none"
              @click="open = false"
            >
              <span class="flex items-center gap-2">
                <svg class="h-3.5 w-3.5 shrink-0 text-[#354B60]" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75"><path stroke-linecap="round" stroke-linejoin="round" d="M2.25 8.25h19.5M2.25 9h19.5m-16.5 5.25h6m-6 2.25h3m-3.75 3h15a2.25 2.25 0 0 0 2.25-2.25V6.75A2.25 2.25 0 0 0 19.5 4.5h-15a2.25 2.25 0 0 0-2.25 2.25v10.5A2.25 2.25 0 0 0 4.5 19.5Z" /></svg>
                <span>Paket &amp; Token</span>
              </span>
              <span class="text-[11.5px] font-semibold" :class="(role || '').toUpperCase() === 'PREMIUM' ? 'text-[#101820]' : 'text-[#354B60]'">
                {{ (role || '').toUpperCase() === 'PREMIUM' ? "Premium" : "Gratis" }}
              </span>
            </router-link>
          </div>

          <div class="border-t border-black/[0.06] pt-1">
            <button
              type="button"
              role="menuitem"
              class="flex h-8 w-full cursor-pointer items-center gap-2 rounded-lg px-2.5 text-[13px] font-medium text-[#B91C1C] transition-colors hover:bg-[#FEE2E2]/60 focus:outline-none"
              @click="open = false; $emit('logout')"
            >
              <svg class="h-3.5 w-3.5 shrink-0" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75"><path stroke-linecap="round" stroke-linejoin="round" d="M15.75 9V5.25A2.25 2.25 0 0 0 13.5 3h-6a2.25 2.25 0 0 0-2.25 2.25v13.5A2.25 2.25 0 0 0 7.5 21h6a2.25 2.25 0 0 0 2.25-2.25V15m3 0 3-3m0 0-3-3m3 3H9" /></svg>
              <span>Keluar</span>
            </button>
          </div>
        </div>
      </div>
    </template>
  </div>
</template>
