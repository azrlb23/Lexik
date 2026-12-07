<script setup lang="ts">
import VerifyCertificateMock from "./VerifyCertificateMock.vue";
import VerifyPhoneMock from "./VerifyPhoneMock.vue";
</script>

<template>
  <div class="flex flex-col items-center gap-3 lg:my-8 lg:origin-center lg:scale-[1.14] lg:flex-row lg:justify-center lg:gap-4">
    <VerifyCertificateMock />

    <div class="flex flex-col items-center gap-1.5" aria-hidden="true">
      <svg class="h-6 w-12 text-[#354B60]" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round">
        <path d="M4 12h16m-5-5 5 5-5 5" />
      </svg>
      <span class="text-[12.5px] font-medium text-[#354B60]">Pindai dengan kamera</span>
    </div>

    <VerifyPhoneMock />
  </div>
</template>
