<script setup lang="ts">
import VerifyCertificateMock from "./VerifyCertificateMock.vue";
import VerifyPhoneMock from "./VerifyPhoneMock.vue";
</script>

<template>
  <div class="flex flex-col items-center gap-3 lg:my-8 lg:origin-center lg:scale-[1.14] lg:flex-row lg:justify-center lg:gap-4">
    <VerifyCertificateMock />

    <div class="flex flex-col items-center gap-1.5" aria-hidden="true">
      <svg class="h-5 w-5 text-[#354B60]" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round">
        <path d="M23 19a2 2 0 0 1-2 2H3a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h4l2-3h6l2 3h4a2 2 0 0 1 2 2z" />
        <circle cx="12" cy="13" r="4" />
      </svg>
      <span class="text-[12.5px] font-medium text-[#354B60]">Pindai dengan kamera</span>
    </div>

    <VerifyPhoneMock />
  </div>
</template>
