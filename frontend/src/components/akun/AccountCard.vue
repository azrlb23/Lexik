<script setup lang="ts">
import { computed, ref } from "vue";
import AccountPasswordSection from "./AccountPasswordSection.vue";
import { authService } from "../../services/authService";
import { useAuthStore } from "../../stores/auth";
import { useNotification } from "../../composables/useNotification";
import { apiErrorMessage } from "../../utils/errorMessage";

const authStore = useAuthStore();
const { showNotification } = useNotification();
const name = ref(authStore.user?.full_name || "");
const savingName = ref(false);

const planLabel = computed(() => (authStore.role === "PREMIUM" ? "Premium" : authStore.role === "ADMIN" ? "Administrator" : "Gratis"));
const joinedLabel = computed(() => {
  const raw = authStore.user?.created_at;
  if (!raw) return "-";
  const d = new Date(raw);
  return Number.isNaN(d.getTime()) ? "-" : d.toLocaleDateString("id-ID", { day: "numeric", month: "short", year: "numeric" });
});
const nameDirty = computed(() => name.value.trim().length >= 2 && name.value.trim() !== (authStore.user?.full_name || ""));

async function saveName() {
  savingName.value = true;
  try {
    await authService.updateProfile(name.value.trim());
    await authStore.fetchProfile();
    showNotification("Nama Anda sudah diperbarui.", "success");
  } catch (err: any) {
    showNotification(apiErrorMessage(err, "Nama belum bisa disimpan."), "error");
  } finally {
    savingName.value = false;
  }
}
</script>

<template>
  <section class="rounded-xl border border-black/[0.06] bg-white p-5 shadow-[0_2px_12px_-4px_rgba(16,24,32,0.06)]">
    <div class="flex flex-wrap items-baseline justify-between gap-2">
      <div>
        <h2 class="text-[16px] font-semibold tracking-[-0.02em] text-[#101820]">Akun</h2>
        <p class="mt-0.5 text-[12.5px] text-[#354B60]">{{ planLabel }} · Bergabung {{ joinedLabel }}</p>
      </div>
    </div>

    <form class="mt-4 border-t border-dotted border-black/[0.12] pt-4" @submit.prevent="saveName">
      <div class="grid grid-cols-1 gap-3.5 sm:grid-cols-2">
        <div>
          <label for="akun-nama" class="block text-[12px] font-medium text-[#354B60]">Nama lengkap</label>
          <input
            id="akun-nama"
            v-model="name"
            type="text"
            autocomplete="name"
            class="mt-1 h-8 w-full rounded-lg border border-black/[0.1] bg-white px-2.5 text-[13px] text-[#101820] focus:border-[#101820] focus:outline-none"
          />
        </div>
        <div>
          <label class="block text-[12px] font-medium text-[#354B60]">Email</label>
          <input
            :value="authStore.user?.email || ''"
            type="email"
            disabled
            class="mt-1 h-8 w-full rounded-lg border border-black/[0.06] bg-[#F8F9FA] px-2.5 text-[13px] text-[#354B60]"
          />
        </div>
      </div>
      <div v-if="nameDirty" class="mt-3">
        <button type="submit" :disabled="savingName" class="vt-btn-dark h-8 cursor-pointer rounded-lg px-3.5 text-[12.5px] font-semibold">
          {{ savingName ? "Menyimpan..." : "Simpan nama" }}
        </button>
      </div>
    </form>

    <AccountPasswordSection />
  </section>
</template>
