<script setup lang="ts">
import { onMounted, onUnmounted, ref } from "vue";
import { useRouter } from "vue-router";
import { AuthCard } from "../components/auth";
import AuthField from "../components/auth/AuthField.vue";
import { useNotification } from "../composables/useNotification";
import { authService } from "../services/authService";
import { useAuthStore } from "../stores/auth";
import { readableDetail } from "../utils/errorMessage";
import { getHomeRouteForRole } from "../utils/navigation";

const router = useRouter();
const authStore = useAuthStore();
const { showNotification } = useNotification();
const code = ref("");
const busy = ref(false);
const errorMessage = ref("");
const cooldown = ref(0);
let timer: ReturnType<typeof setInterval> | null = null;

function startCooldown(seconds = 60) {
  cooldown.value = seconds;
  if (timer) clearInterval(timer);
  timer = setInterval(() => { cooldown.value = Math.max(0, cooldown.value - 1); if (!cooldown.value && timer) clearInterval(timer); }, 1000);
}

async function submit() {
  errorMessage.value = "";
  if (!/^\d{6}$/.test(code.value.trim())) { errorMessage.value = "Masukkan 6 digit kode dari email Anda."; return; }
  busy.value = true;
  try {
    await authService.verifyEmail(code.value.trim());
    await authStore.fetchProfile();
    showNotification("Email terverifikasi. Akun Anda siap dipakai.", "success");
    router.push(getHomeRouteForRole(authStore.role));
  } catch (err: any) {
    errorMessage.value = readableDetail(err?.response?.data?.detail, "Kode belum bisa diverifikasi.");
  } finally {
    busy.value = false;
  }
}

async function resend() {
  errorMessage.value = "";
  try {
    await authService.resendVerification();
    showNotification("Kode baru dikirim. Periksa kotak masuk dan folder spam.", "info");
    startCooldown();
  } catch (err: any) {
    errorMessage.value = readableDetail(err?.response?.data?.detail, "Kode belum bisa dikirim ulang.");
  }
}

async function switchAccount() {
  await authStore.logout();
  router.push("/login");
}

onMounted(() => startCooldown(30));
onUnmounted(() => { if (timer) clearInterval(timer); });
</script>

<template>
  <AuthCard title="Verifikasi email" :subtitle="['Kami mengirim kode 6 digit ke', authStore.user?.email || 'email Anda']">
    <div class="mb-4 rounded-xl border border-amber-200 bg-amber-50/70 p-3.5 text-[13.5px] leading-relaxed text-[#78350F]">
      Email belum terverifikasi. Masukkan kode 6 digit di bawah, atau klik <strong>"Ganti email / Daftar ulang"</strong> jika alamat email salah.
    </div>
    <form class="space-y-6" @submit.prevent="submit">
      <p v-if="errorMessage" role="alert" class="text-[14px] leading-[1.6] text-[#B91C1C]">{{ errorMessage }}</p>
      <AuthField id="verify-code" v-model="code" label="Kode verifikasi" inputmode="numeric" autocomplete="one-time-code" placeholder="123456" :disabled="busy" />
      <button type="submit" :disabled="busy" class="vt-btn-dark inline-flex h-[52px] w-full cursor-pointer items-center justify-center rounded-full px-6 text-[15px] font-semibold disabled:cursor-not-allowed disabled:opacity-50">
        {{ busy ? "Memeriksa..." : "Verifikasi" }}
      </button>
      <div class="flex flex-col gap-1 text-[14px] text-[#4B4757] sm:flex-row sm:items-center sm:justify-between">
        <button type="button" :disabled="cooldown > 0" class="inline-flex min-h-[44px] cursor-pointer items-center font-medium text-[#0F766E] hover:underline disabled:cursor-not-allowed disabled:text-[#5E5A6B] disabled:no-underline" @click="resend">
          {{ cooldown > 0 ? `Kirim ulang kode (${cooldown} dtk)` : "Kirim ulang kode" }}
        </button>
        <button type="button" class="inline-flex min-h-[44px] cursor-pointer items-center font-medium text-[#5E5A6B] hover:underline" @click="switchAccount">Ganti email / Daftar ulang</button>
      </div>
    </form>
  </AuthCard>
</template>
