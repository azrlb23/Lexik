<script setup lang="ts">
import { onMounted } from "vue";
import ProfileCard from "../components/akun/ProfileCard.vue";
import PasswordCard from "../components/akun/PasswordCard.vue";
import PlanStatusCard from "../components/akun/PlanStatusCard.vue";
import DeleteAccountCard from "../components/akun/DeleteAccountCard.vue";
import { useAuthStore } from "../stores/auth";

const authStore = useAuthStore();
onMounted(() => { void authStore.fetchProfile(); });
</script>

<template>
  <div class="mx-auto max-w-[1360px] px-4 pb-24 pt-5 font-['Helvetica_Neue',Helvetica,Inter,system-ui,sans-serif] text-[#101820] sm:px-6 sm:pt-7">
    <h1 class="mb-6 text-[20px] font-semibold tracking-[-0.02em] text-[#101820]">Pengaturan Akun</h1>
    <div class="space-y-8">
      <div class="grid gap-8 lg:grid-cols-2 lg:gap-12">
        <ProfileCard />
        <PasswordCard />
      </div>
      <div v-if="!authStore.isAdmin" class="border-t border-black/[0.06] pt-7">
        <PlanStatusCard />
      </div>
      <div class="border-t border-black/[0.06] pt-7">
        <DeleteAccountCard />
      </div>
    </div>
  </div>
</template>
