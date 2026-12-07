<script setup lang="ts">
import { ref } from "vue";
import { useRouter } from "vue-router";
import { UploadDropzone } from "../components/dashboard";
import { useAuthStore } from "../stores/auth";
import { useNotification, useSectionReveal } from "../composables";
import { apiErrorMessage } from "../utils/errorMessage";
import { documentService } from "../services/documentService";

const router = useRouter();
const authStore = useAuthStore();
const { showNotification } = useNotification();
const { sectionRef, isVisible } = useSectionReveal({ threshold: 0.06, rootMargin: "0px" });
const isUploading = ref(false);

async function handleStartAudit(payload: { file: File; depth: "FULL" | "TIER1_ONLY"; cost: number }) {
  const cost = payload.cost;
  if (authStore.tokenBalance < cost) {
    showNotification(`Saldo token tidak cukup (butuh ${cost}).`, "warning");
    router.push("/billing");
    return;
  }
  isUploading.value = true;
  try {
    await documentService.upload(payload.file, payload.depth);
    showNotification(`Naskah "${payload.file.name}" masuk antrean.`, "success");
    await authStore.fetchProfile();
    router.push("/riwayat");
  } catch (err: any) {
    showNotification(apiErrorMessage(err, "Gagal mengunggah."), "error");
  } finally {
    isUploading.value = false;
  }
}
</script>

<template>
  <div ref="sectionRef" class="vt-section mx-auto max-w-[1360px] px-4 pb-16 pt-5 font-['Helvetica_Neue',Helvetica,Inter,system-ui,sans-serif] text-[#101820] sm:px-6 sm:pt-7" :class="{ 'is-visible': isVisible }">
    <h1 class="mb-4 text-[20px] font-semibold tracking-[-0.02em] text-[#101820]">Periksa Naskah</h1>

    <div class="vt-reveal vt-d-1">
      <UploadDropzone :is-uploading="isUploading" :token-balance="authStore.tokenBalance" @start-audit="handleStartAudit" @topup="router.push('/billing')" />
    </div>
  </div>
</template>
