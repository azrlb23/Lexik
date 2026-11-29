<script setup lang="ts">
import { onMounted, watch } from "vue";
import { useVerifyLookup } from "../composables/useVerifyLookup";
import { VerifySearchBox, CertificateDetailsCard, VerifyHowItWorks } from "../components/verify";

const {
  route, isValid, isChecking, isInvoiceMode, invoiceOrderId, invoiceLoading, invoiceInfo, serverReason, certDetails,
  handleLookup, lookupInvoice, resetVerification, shareValidationLink,
} = useVerifyLookup();

onMounted(() => {
  const p = route.params.uuid as string;
  if (p && p.trim()) void handleLookup(p);
});

watch(() => route.query, (q) => {
  isInvoiceMode.value = q.type === "invoice";
  invoiceOrderId.value = typeof q.order_id === "string" ? q.order_id.trim() : "";
  if (isInvoiceMode.value && invoiceOrderId.value) void lookupInvoice(invoiceOrderId.value);
}, { immediate: true });

watch(() => route.params.uuid, (n) => {
  if (!n) { certDetails.value.uuid = ""; isValid.value = false; }
  else if (typeof n === "string" && n !== certDetails.value.uuid) void handleLookup(n);
});
</script>

<template>
  <div class="mx-auto max-w-[1180px] px-4 pb-16 pt-6 font-sans sm:px-6 sm:pt-9">
    <div class="mx-auto mb-7 max-w-2xl text-center animate-fade-up">
      <h1 class="text-[28px] font-semibold leading-[1.12] tracking-[-0.035em] text-[#14111C] sm:text-[34px]">Pastikan sertifikat itu benar-benar asli.</h1>
      <p class="mx-auto mt-3 max-w-[520px] text-[15px] leading-[1.6] text-[#4B4757]">Masukkan kode UUID dari lembar sertifikat atau pindai kode QR-nya. Hasilnya langsung tampil di sini.</p>
    </div>

    <div class="animate-fade-up [animation-delay:150ms]">
      <VerifySearchBox :initialValue="certDetails.uuid" :loading="isChecking" @verify="handleLookup" />
    </div>

    <div class="mt-14 animate-fade-up [animation-delay:300ms]">
      <div v-if="isChecking" class="mx-auto flex max-w-[620px] items-center gap-5 rounded-[36px] bg-white p-7 shadow-float sm:p-9" role="status">
        <svg class="h-9 w-9 shrink-0 animate-spin motion-reduce:animate-none" viewBox="0 0 36 36" fill="none" aria-hidden="true">
          <circle cx="18" cy="18" r="15" stroke="#E6ECEB" stroke-width="4" />
          <path d="M18 3 a15 15 0 0 1 15 15" stroke="#0F766E" stroke-width="4" stroke-linecap="round" />
        </svg>
        <div>
          <div class="text-[17px] font-semibold tracking-[-0.02em] text-[#14111C]">Memeriksa sertifikat</div>
          <div class="mt-0.5 text-[13.5px] text-[#5E5A6B]">Mencocokkan kode dengan catatan audit resmi.</div>
        </div>
      </div>

      <CertificateDetailsCard v-else-if="certDetails.uuid && isValid" :details="certDetails" @reset="resetVerification" @copyLink="shareValidationLink" />

      <div v-else-if="certDetails.uuid && !isValid" class="mx-auto max-w-[760px] rounded-[36px] bg-white p-8 shadow-float sm:p-10">
        <h2 class="text-[22px] font-semibold tracking-[-0.03em] text-[#14111C]">Sertifikat tidak ditemukan</h2>
        <p class="mt-3 text-[15px] leading-[1.7] text-[#4B4757]">
          Kode <code class="rounded-[8px] bg-[#FEE2E2] px-2 py-0.5 font-mono text-[13px] text-[#991B1B]">{{ certDetails.uuid }}</code>
          {{ serverReason || "tidak terdaftar atau sudah kedaluwarsa." }}
        </p>
        <button type="button" @click="resetVerification" class="vt-btn-dark mt-7 inline-flex h-11 cursor-pointer items-center rounded-full px-6 text-[13.5px] font-semibold">Periksa kode lain</button>
      </div>

      <div v-else-if="isInvoiceMode" class="mx-auto max-w-[760px] rounded-[36px] bg-white p-8 shadow-float sm:p-10">
        <h2 class="text-[22px] font-semibold tracking-[-0.03em] text-[#14111C]">Verifikasi Invoice Pembayaran</h2>
        <p v-if="invoiceLoading" class="mt-3 text-[15px] leading-[1.7] text-[#5E5A6B]">Memeriksa catatan pembayaran invoice...</p>
        <p v-else-if="invoiceInfo" class="mt-3 text-[15px] leading-[1.7] text-[#4B4757]">
          Invoice <code class="rounded-[8px] bg-[#E6ECEB] px-2 py-0.5 font-mono text-[13px] text-[#0F766E]">{{ invoiceOrderId }}</code>
          berstatus <strong>{{ invoiceInfo.status }}</strong> ({{ invoiceInfo.package_name }}, Rp {{ Number(invoiceInfo.gross_amount || 0).toLocaleString("id-ID") }}, akun {{ invoiceInfo.customer_email }}).
        </p>
        <p v-else class="mt-3 text-[15px] leading-[1.7] text-[#4B4757]">
          Invoice <code class="rounded-[8px] bg-[#FEE2E2] px-2 py-0.5 font-mono text-[13px] text-[#991B1B]">{{ invoiceOrderId || "-" }}</code>
          tidak ditemukan pada catatan pembayaran resmi.
        </p>
        <button type="button" @click="resetVerification" class="vt-btn-dark mt-7 inline-flex h-11 cursor-pointer items-center rounded-full px-6 text-[13.5px] font-semibold">Periksa sertifikat lain</button>
      </div>

      <VerifyHowItWorks v-else />
    </div>
  </div>
</template>
