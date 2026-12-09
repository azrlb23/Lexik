<script setup lang="ts">
import { computed, ref } from "vue";
import AuthField from "../auth/AuthField.vue";
import { authService } from "../../services/authService";
import { useAuthStore } from "../../stores/auth";
import { useNotification } from "../../composables/useNotification";
import { apiErrorMessage } from "../../utils/errorMessage";

const authStore = useAuthStore();
const { showNotification } = useNotification();
const name = ref(authStore.user?.full_name || "");
const saving = ref(false);

const planLabel = computed(() => (authStore.role === "PREMIUM" ? "Premium" : authStore.role === "ADMIN" ? "Administrator" : "Gratis"));
const joinedLabel = computed(() => {
  const raw = authStore.user?.created_at;
  if (!raw) return "-";
  const d = new Date(raw);
  return Number.isNaN(d.getTime()) ? "-" : d.toLocaleDateString("id-ID", { day: "numeric", month: "long", year: "numeric" });
});
const aiQuotaLabel = computed(() =>
  authStore.role === "FREE" ? `${authStore.user?.ai_trial_remaining ?? 3} percobaan` : "Penuh"
);
const dirty = computed(() => name.value.trim().length >= 2 && name.value.trim() !== (authStore.user?.full_name || ""));

async function save() {
  saving.value = true;
  try {
    await authService.updateProfile(name.value.trim());
    await authStore.fetchProfile();
    showNotification("Nama Anda sudah diperbarui.", "success");
  } catch (err: any) {
    showNotification(apiErrorMessage(err, "Nama belum bisa disimpan."), "error");
  } finally {
    saving.value = false;
  }
}
</script>

<template>
  <section class="space-y-5" aria-labelledby="profil-judul">
    <h2 id="profil-judul" class="text-[22px] font-semibold tracking-[-0.03em] text-[#101820]">Profil</h2>
    <dl class="grid grid-cols-1 gap-4 border-y border-black/[0.05] py-5 sm:grid-cols-2">
      <div class="min-w-0">
        <dt class="text-[13px] font-medium text-[#354B60]">Email</dt>
        <dd class="mt-1 truncate text-[15px] font-semibold text-[#101820]">{{ authStore.user?.email }}</dd>
      </div>
      <div>
        <dt class="text-[13px] font-medium text-[#354B60]">Paket</dt>
        <dd class="mt-1 text-[15px] font-semibold text-[#101820]">{{ planLabel }}</dd>
      </div>
      <div>
        <dt class="text-[13px] font-medium text-[#354B60]">Bergabung</dt>
        <dd class="mt-1 text-[15px] font-semibold text-[#101820]">{{ joinedLabel }}</dd>
      </div>
      <div>
        <dt class="text-[13px] font-medium text-[#354B60]">Sisa kuota AI</dt>
        <dd class="mt-1 text-[15px] font-semibold text-[#101820]">{{ aiQuotaLabel }}</dd>
      </div>
    </dl>
    <form class="space-y-5" @submit.prevent="save">
      <AuthField id="akun-nama" v-model="name" label="Nama lengkap" autocomplete="name" />
      <Transition name="vt-mac-alert">
        <p v-if="name.trim().length < 2" class="-mt-2 text-[13px] font-medium text-[#B91C1C]" role="alert">Nama lengkap minimal 2 karakter.</p>
      </Transition>
      <button
        type="submit"
        :disabled="!dirty || saving"
        class="vt-btn-dark inline-flex h-9 w-full cursor-pointer items-center justify-center rounded-lg px-4 text-[13.5px] font-semibold focus:outline-none focus-visible:ring-2 focus-visible:ring-[#354B60] focus-visible:ring-offset-2 disabled:cursor-not-allowed disabled:opacity-40 sm:w-auto"
      >{{ saving ? "Menyimpan..." : "Simpan nama" }}</button>
    </form>
  </section>
</template>
