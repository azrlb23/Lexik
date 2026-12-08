<script setup lang="ts">
import VerifyCertificateMock from "./VerifyCertificateMock.vue";
import VerifyPhoneMock from "./VerifyPhoneMock.vue";
</script>

<template>
  <div class="flex flex-col items-center gap-3 lg:my-8 lg:origin-center lg:scale-[1.14] lg:flex-row lg:justify-center lg:gap-4">
    <VerifyCertificateMock />

    <div class="flex items-center gap-2 text-[#7394AC]" aria-hidden="true">
      <span class="hidden h-px w-8 border-t border-dashed border-black/[0.18] lg:block"></span>
      <svg class="h-4 w-4 rotate-90 lg:rotate-0" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">
        <path d="M5 12h14m-5-5 5 5-5 5" />
      </svg>
      <span class="hidden h-px w-8 border-t border-dashed border-black/[0.18] lg:block"></span>
    </div>

    <VerifyPhoneMock />
  </div>
</template>
