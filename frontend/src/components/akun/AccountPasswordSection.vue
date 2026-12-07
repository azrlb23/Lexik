<script setup lang="ts">
import { computed, ref } from "vue";
import { useRouter } from "vue-router";
import AuthField from "../auth/AuthField.vue";
import { authService } from "../../services/authService";
import { useAuthStore } from "../../stores/auth";
import { useNotification } from "../../composables/useNotification";
import { apiErrorMessage } from "../../utils/errorMessage";

const router = useRouter();
const authStore = useAuthStore();
const { showNotification } = useNotification();

const editing = ref(false);
const oldPassword = ref("");
const newPassword = ref("");
const confirm = ref("");
const saving = ref(false);
const loggingOutAll = ref(false);

const ready = computed(() => oldPassword.value && newPassword.value.length >= 8 && confirm.value === newPassword.value);

async function submitPassword() {
  saving.value = true;
  try {
    await authService.changePassword(oldPassword.value, newPassword.value);
    showNotification("Kata sandi diganti. Silakan masuk kembali.", "success");
    await authStore.logout();
    router.push("/login");
  } catch (err: any) {
    showNotification(apiErrorMessage(err, "Kata sandi belum bisa diganti."), "error");
  } finally {
    saving.value = false;
  }
}

async function handleLogoutAll() {
  loggingOutAll.value = true;
  try {
    await authService.logoutAll();
    await authStore.logout();
    showNotification("Semua sesi perangkat telah dikeluarkan.", "success");
    router.push("/login");
  } catch (err: any) {
    showNotification(apiErrorMessage(err, "Gagal mengeluarkan semua perangkat."), "error");
  } finally {
    loggingOutAll.value = false;
  }
}
</script>

<template>
  <div class="mt-5 border-t border-dotted border-black/[0.12] pt-5">
    <label class="block text-[12.5px] font-medium text-[#354B60]">Kata sandi</label>
    <div v-if="!editing" class="mt-1.5 flex flex-wrap items-center gap-3">
      <input
        type="password"
        value="••••••••••••"
        disabled
        aria-label="Kata sandi tersembunyi"
        class="h-9 flex-1 rounded-lg border border-black/[0.06] bg-[#F8F9FA] px-3 text-[13.5px] tracking-widest text-[#354B60]"
      />
      <button type="button" class="cursor-pointer text-[13px] font-medium text-[#354B60] hover:text-[#101820]" @click="editing = true">
        Ubah kata sandi
      </button>
    </div>

    <form v-else class="mt-3 space-y-3" @submit.prevent="submitPassword">
      <AuthField id="sandi-lama" v-model="oldPassword" type="password" label="Kata sandi saat ini" autocomplete="current-password" revealable />
      <div class="grid grid-cols-1 gap-3 sm:grid-cols-2">
        <AuthField id="sandi-baru" v-model="newPassword" type="password" label="Kata sandi baru" placeholder="Min. 8 karakter" autocomplete="new-password" revealable />
        <AuthField id="sandi-ulang" v-model="confirm" type="password" label="Ulangi kata sandi" autocomplete="new-password" />
      </div>
      <div class="flex flex-wrap items-center gap-2 pt-1">
        <button type="submit" :disabled="!ready || saving" class="vt-btn-dark h-8 cursor-pointer rounded-lg px-3.5 text-[12.5px] font-semibold disabled:opacity-40">
          {{ saving ? "Menyimpan..." : "Simpan sandi" }}
        </button>
        <button type="button" class="vt-btn-light h-8 cursor-pointer rounded-lg px-3.5 text-[12.5px] font-semibold" @click="editing = false">Batal</button>
        <router-link to="/forgot-password" class="ml-auto text-[12.5px] text-[#354B60] hover:underline">Lupa sandi?</router-link>
      </div>
    </form>

    <div class="mt-3 text-[12.5px]">
      <button type="button" :disabled="loggingOutAll" class="cursor-pointer font-medium text-[#354B60] hover:text-[#101820]" @click="handleLogoutAll">
        {{ loggingOutAll ? "Mengeluarkan..." : "Keluar dari semua perangkat" }}
      </button>
    </div>
  </div>
</template>
