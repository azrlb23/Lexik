<script setup lang="ts">
import { onMounted, onUnmounted, ref } from "vue";
import { useAdminData, useSectionReveal } from "../composables";
import { UserTable } from "../components/admin";

const { sectionRef, isVisible } = useSectionReveal({ threshold: 0.06, rootMargin: "0px" });
const { loading, error, users, usersMeta, fetchUsers } = useAdminData();

const search = ref("");
const selectedRole = ref("");
const page = ref(1);
let debounceTimer: ReturnType<typeof setTimeout> | null = null;

function loadUsers() {
  void fetchUsers({ q: search.value, role: selectedRole.value, page: page.value });
}

function handleSearch(value: string) {
  search.value = value;
  page.value = 1;
  if (debounceTimer) clearTimeout(debounceTimer);
  debounceTimer = setTimeout(loadUsers, 300);
}

function handleRole(role: string) {
  if (debounceTimer) clearTimeout(debounceTimer);
  selectedRole.value = role;
  page.value = 1;
  loadUsers();
}

function handlePage(nextPage: number) {
  if (debounceTimer) clearTimeout(debounceTimer);
  page.value = nextPage;
  loadUsers();
}

onMounted(loadUsers);
onUnmounted(() => {
  if (debounceTimer) clearTimeout(debounceTimer);
});
</script>

<template>
  <div ref="sectionRef" class="vt-section mx-auto max-w-[1360px] px-4 pb-24 pt-5 text-[#101820] sm:px-6 sm:pt-7" :class="{ 'is-visible': isVisible }">
    <div class="vt-reveal mb-6 flex flex-col gap-5 sm:flex-row sm:items-end sm:justify-between">
      <h1 class="text-[24px] font-semibold leading-[1.18] tracking-[-0.03em] text-[#101820] sm:text-[28px]">
        Daftar pengguna terdaftar.
      </h1>
      <button type="button" :disabled="loading" class="inline-flex h-11 cursor-pointer items-center justify-center gap-2 rounded-full border border-black/[0.06] bg-white px-6 text-[14.5px] font-semibold text-[#101820] shadow-[0_2px_12px_-4px_rgba(16,24,32,0.06)] transition-colors hover:bg-[#F4F5F7] focus:outline-none focus-visible:ring-2 focus-visible:ring-[#354B60] disabled:cursor-not-allowed disabled:opacity-50" @click="loadUsers">
        <svg class="h-4 w-4 text-[#354B60]" :class="{ 'animate-spin': loading }" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M21 12a9 9 0 1 1-9-9c2.52 0 4.93 1 6.74 2.74L21 8" /><path d="M21 3v5h-5" /></svg>
        <span>Muat ulang</span>
      </button>
    </div>

    <div v-if="error && !loading" class="vt-reveal mb-6 flex flex-col gap-3 rounded-xl border border-black/[0.06] bg-white p-6 shadow-[0_2px_12px_-4px_rgba(16,24,32,0.06)] sm:flex-row sm:items-center sm:justify-between" role="alert">
      <p class="text-[15px] font-medium text-[#B91C1C]">{{ error }}</p>
      <button type="button" class="inline-flex h-10 cursor-pointer items-center justify-center rounded-full bg-[#101820] px-6 text-[14px] font-semibold text-white transition-colors hover:bg-[#354B60] focus:outline-none focus-visible:ring-2 focus-visible:ring-[#354B60]" @click="loadUsers">Coba lagi</button>
    </div>

    <div class="vt-reveal vt-d-1">
      <UserTable
        :users="users"
        :loading="loading"
        :page="usersMeta.page"
        :pages="usersMeta.pages"
        :total="usersMeta.total"
        :search="search"
        :selected-role="selectedRole"
        @update:search="handleSearch"
        @update:selected-role="handleRole"
        @change-page="handlePage"
      />
    </div>
  </div>
</template>
