<script setup lang="ts">
import { onMounted } from "vue";
import AccountCard from "../components/akun/AccountCard.vue";
import AccountBillingCard from "../components/akun/AccountBillingCard.vue";
import DeleteAccountCard from "../components/akun/DeleteAccountCard.vue";
import { useAuthStore } from "../stores/auth";

const authStore = useAuthStore();
onMounted(() => { void authStore.fetchProfile(); });
</script>

<template>
  <div class="mx-auto max-w-[1360px] px-4 pb-24 pt-5 font-['Helvetica_Neue',Helvetica,Inter,system-ui,sans-serif] text-[#101820] sm:px-6 sm:pt-7">
    <h1 class="mb-6 text-[20px] font-semibold tracking-[-0.02em] text-[#101820]">Pengaturan Akun</h1>
    <div class="grid grid-cols-1 gap-8 lg:grid-cols-12 lg:items-start">
      <div class="space-y-6 lg:col-span-7">
        <AccountCard />
        <div class="border-t border-black/[0.06] pt-6">
          <DeleteAccountCard />
        </div>
      </div>
      <div v-if="!authStore.isAdmin" class="lg:col-span-5">
        <AccountBillingCard />
      </div>
    </div>
  </div>
</template>
