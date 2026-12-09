<script setup lang="ts">
import { computed, ref } from "vue";
import { useRouter } from "vue-router";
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
const showOld = ref(false);
const showNew = ref(false);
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
  <div class="mt-4 border-t border-dotted border-black/[0.12] pt-4">
    <label class="block text-[12px] font-medium text-[#354B60]">Kata sandi</label>
    <div class="mt-1 flex flex-wrap items-center gap-3">
      <input
        type="password"
        value="••••••••••••"
        disabled
        aria-label="Kata sandi tersembunyi"
        class="h-9 flex-1 border-0 border-b border-black/[0.08] bg-transparent px-0 text-[14px] tracking-widest text-[#354B60]"
      />
      <button type="button" class="cursor-pointer text-[12.5px] font-medium text-[#354B60] hover:text-[#101820]" @click="editing = !editing">
        {{ editing ? "Tutup" : "Ubah kata sandi" }}
      </button>
    </div>

    <Transition name="vt-mac-expand">
      <form v-if="editing" class="mt-4 space-y-3.5" @submit.prevent="submitPassword">
      <div>
        <label for="sandi-lama" class="block text-[12px] font-medium text-[#354B60]">Kata sandi saat ini</label>
        <div class="relative mt-1">
          <input
            id="sandi-lama"
            v-model="oldPassword"
            :type="showOld ? 'text' : 'password'"
            autocomplete="current-password"
            class="h-9 w-full border-0 border-b border-black/[0.14] bg-transparent pr-8 text-[14px] text-[#101820] focus:border-[#101820] focus:outline-none"
          />
          <button type="button" aria-label="Tampilkan sandi" class="absolute right-0 top-1/2 -translate-y-1/2 cursor-pointer text-[#354B60] hover:text-[#101820]" @click="showOld = !showOld">
            <svg class="h-4 w-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><path stroke-linecap="round" stroke-linejoin="round" d="M2 12s3.5-7 10-7 10 7 10 7-3.5 7-10 7-10-7-10-7Z"/><circle cx="12" cy="12" r="3"/></svg>
          </button>
        </div>
      </div>

      <div class="grid grid-cols-1 gap-4 sm:grid-cols-2">
        <div>
          <label for="sandi-baru" class="block text-[12px] font-medium text-[#354B60]">Kata sandi baru</label>
          <div class="relative mt-1">
            <input
              id="sandi-baru"
              v-model="newPassword"
              :type="showNew ? 'text' : 'password'"
              placeholder="Min. 8 karakter"
              autocomplete="new-password"
              class="h-9 w-full border-0 border-b border-black/[0.14] bg-transparent pr-8 text-[14px] text-[#101820] placeholder:text-[#7394AC]/70 focus:border-[#101820] focus:outline-none"
            />
            <button type="button" aria-label="Tampilkan sandi baru" class="absolute right-0 top-1/2 -translate-y-1/2 cursor-pointer text-[#354B60] hover:text-[#101820]" @click="showNew = !showNew">
              <svg class="h-4 w-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><path stroke-linecap="round" stroke-linejoin="round" d="M2 12s3.5-7 10-7 10 7 10 7-3.5 7-10 7-10-7-10-7Z"/><circle cx="12" cy="12" r="3"/></svg>
            </button>
          </div>
        </div>
        <div>
          <label for="sandi-ulang" class="block text-[12px] font-medium text-[#354B60]">Ulangi kata sandi</label>
          <input
            id="sandi-ulang"
            v-model="confirm"
            type="password"
            autocomplete="new-password"
            class="mt-1 h-9 w-full border-0 border-b border-black/[0.14] bg-transparent px-0 text-[14px] text-[#101820] focus:border-[#101820] focus:outline-none"
          />
        </div>
      </div>

      <div class="flex flex-wrap items-center gap-2 pt-1">
        <button type="submit" :disabled="!ready || saving" class="vt-btn-dark h-8 cursor-pointer rounded-lg px-3.5 text-[12.5px] font-semibold disabled:opacity-40">
          {{ saving ? "Menyimpan..." : "Simpan sandi" }}
        </button>
        <button type="button" class="vt-btn-light h-8 cursor-pointer rounded-lg px-3.5 text-[12.5px] font-semibold" @click="editing = false">Batal</button>
        <router-link to="/forgot-password" class="ml-auto text-[12.5px] text-[#354B60] hover:underline">Lupa sandi?</router-link>
      </div>
      </form>
    </Transition>

    <div class="mt-3 text-[12.5px]">
      <button type="button" :disabled="loggingOutAll" class="cursor-pointer font-medium text-[#354B60] hover:text-[#101820]" @click="handleLogoutAll">
        {{ loggingOutAll ? "Mengeluarkan..." : "Keluar dari semua perangkat" }}
      </button>
    </div>
  </div>
</template>
