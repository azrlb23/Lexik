<script setup lang="ts">
import { computed, ref } from "vue";
import { useRouter } from "vue-router";
import AuthField from "../auth/AuthField.vue";
import { authService } from "../../services/authService";
import { useAuthStore } from "../../stores/auth";
import { useNotification } from "../../composables/useNotification";
import { useModalA11y } from "../../composables/useModalA11y";
import { apiErrorMessage } from "../../utils/errorMessage";

const router = useRouter();
const authStore = useAuthStore();
const { showNotification } = useNotification();
const open = ref(false);
const modalRef = ref<HTMLElement | null>(null);
useModalA11y(open, modalRef, () => { open.value = false; });
const typed = ref("");
const password = ref("");
const busy = ref(false);
const confirmed = computed(() => typed.value.trim().toUpperCase() === "HAPUS");

async function removeAccount() {
  busy.value = true;
  try {
    await authService.deleteAccount({ password: password.value || undefined, confirm: true });
    await authStore.logout();
    showNotification("Akun dan seluruh naskah Anda sudah dihapus.", "info");
    router.push("/");
  } catch (err: any) {
    showNotification(apiErrorMessage(err, "Akun belum bisa dihapus."), "error");
    busy.value = false;
  }
}
</script>

<template>
  <section aria-labelledby="hapus-judul">
    <div class="flex flex-col gap-5 sm:flex-row sm:items-center sm:justify-between">
      <div class="max-w-xl">
        <h2 id="hapus-judul" class="text-[22px] font-semibold tracking-[-0.03em] text-[#101820]">Hapus akun</h2>
        <p class="mt-2 text-[15px] leading-relaxed text-[#354B60]">
          Akun, seluruh naskah, laporan, dan riwayat parafrase dihapus permanen. Sisa token tidak dapat dikembalikan.
        </p>
      </div>
      <button
        type="button"
        aria-label="Hapus akun saya"
        title="Hapus akun saya"
        class="flex h-9 w-9 flex-shrink-0 cursor-pointer items-center justify-center rounded-full bg-[#FEE2E2] text-[#B91C1C] transition-colors hover:bg-[#FECACA] focus:outline-none focus-visible:ring-2 focus-visible:ring-[#354B60]"
        @click="open = true"
      >
        <svg class="h-4 w-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" aria-hidden="true">
          <path stroke-linecap="round" stroke-linejoin="round" d="M3 6h18M8 6V4a1 1 0 011-1h6a1 1 0 011 1v2m2 0v14a2 2 0 01-2 2H8a2 2 0 01-2-2V6h12Z" />
        </svg>
      </button>
    </div>

    <Teleport to="body">
      <Transition name="vt-mac-modal">
        <div v-if="open" class="fixed inset-0 z-[70] flex items-end justify-center bg-[#101820]/35 p-4 backdrop-blur-[2px] sm:items-center" @click.self="open = false">
          <div ref="modalRef" tabindex="-1" class="vt-mac-dialog w-full max-w-md rounded-lg border border-black/[0.06] bg-white p-5 shadow-float focus:outline-none" role="dialog" aria-modal="true" aria-labelledby="hapus-konfirmasi">
            <h3 id="hapus-konfirmasi" class="text-[18px] font-semibold tracking-[-0.02em] text-[#101820]">Yakin menghapus akun?</h3>
            <p class="mt-1.5 text-[14px] leading-relaxed text-[#354B60]">Tindakan ini tidak bisa dibatalkan. Ketik HAPUS untuk melanjutkan.</p>
            <div class="mt-4 space-y-3.5">
              <AuthField id="hapus-ketik" v-model="typed" label="Ketik HAPUS" />
              <AuthField id="hapus-sandi" v-model="password" type="password" label="Kata sandi akun (kosongkan jika login Google tanpa sandi)" />
            </div>
            <div class="mt-5 flex flex-col-reverse gap-2 sm:flex-row sm:justify-end">
              <button type="button" class="vt-btn-light inline-flex h-10 cursor-pointer items-center justify-center rounded-lg px-4 text-[13.5px] font-semibold" @click="open = false">Batal</button>
              <button
                type="button"
                :disabled="!confirmed || busy"
                class="vt-btn-dark inline-flex h-10 cursor-pointer items-center justify-center rounded-lg px-4 text-[13.5px] font-semibold disabled:cursor-not-allowed disabled:opacity-40"
                @click="removeAccount"
              >{{ busy ? "Menghapus..." : "Hapus permanen" }}</button>
            </div>
          </div>
        </div>
      </Transition>
    </Teleport>
  </section>
</template>
