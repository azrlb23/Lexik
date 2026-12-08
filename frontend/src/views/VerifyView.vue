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
  <div class="mx-auto max-w-[1180px] px-4 pb-16 pt-6 text-[#101820] sm:px-6 sm:pt-9">
    <div class="mx-auto mb-7 max-w-2xl text-center animate-fade-up">
      <h1 class="text-[28px] font-semibold leading-[1.12] tracking-[-0.035em] text-[#101820] sm:text-[34px]">Pastikan sertifikat itu benar-benar asli.</h1>
      <p class="mx-auto mt-3 max-w-[520px] text-[15px] leading-[1.6] text-[#354B60]">Masukkan kode UUID dari lembar sertifikat atau pindai kode QR-nya. Hasilnya langsung tampil di sini.</p>
    </div>

    <div class="animate-fade-up [animation-delay:150ms]">
      <VerifySearchBox :initialValue="certDetails.uuid" :loading="isChecking" @verify="handleLookup" />
    </div>

    <div class="mt-14 animate-fade-up [animation-delay:300ms]">
      <Transition
        mode="out-in"
        enter-active-class="transition duration-300 ease-out"
        enter-from-class="opacity-0 translate-y-2"
        enter-to-class="opacity-100 translate-y-0"
        leave-active-class="transition duration-150 ease-in"
        leave-from-class="opacity-100 translate-y-0"
        leave-to-class="opacity-0 -translate-y-1"
      >
        <div
          v-if="isChecking"
        class="mx-auto max-w-[980px] animate-pulse rounded-xl border border-black/[0.06] bg-white p-7 pt-10 shadow-[0_2px_12px_-4px_rgba(16,24,32,0.06)] sm:p-12"
        role="status"
        aria-label="Memeriksa sertifikat"
      >
        <div class="h-4 w-44 rounded bg-[#EAECEF]" />
        <div class="mt-9 grid items-center gap-10 md:grid-cols-12 md:gap-12">
          <div class="md:col-span-5">
            <div class="mx-auto h-[210px] w-[210px] rounded-full bg-[#F4F5F7] md:mx-0" />
            <div class="mx-auto mt-5 h-4 w-36 rounded bg-[#EAECEF] md:mx-0" />
            <div class="mx-auto mt-2 h-3 w-44 rounded bg-[#F4F5F7] md:mx-0" />
          </div>
          <div class="md:col-span-7">
            <div class="space-y-5">
              <div v-for="n in 3" :key="n" class="space-y-1.5">
                <div class="h-3 w-24 rounded bg-[#F4F5F7]" />
                <div class="h-5 w-64 max-w-full rounded bg-[#EAECEF]" />
              </div>
            </div>
            <div class="mt-8 space-y-4">
              <div v-for="n in 3" :key="n" class="space-y-2">
                <div class="flex justify-between"><div class="h-3.5 w-28 rounded bg-[#EAECEF]" /><div class="h-3.5 w-12 rounded bg-[#EAECEF]" /></div>
                <div class="h-1.5 w-full rounded-full bg-[#F4F5F7]" />
              </div>
            </div>
          </div>
        </div>
        <div class="mt-10 flex flex-col gap-3 sm:flex-row sm:justify-between">
          <div class="h-11 w-full rounded-full bg-[#EAECEF] sm:w-40" />
          <div class="h-11 w-full rounded-full bg-[#F4F5F7] sm:w-40" />
        </div>
      </div>

      <CertificateDetailsCard v-else-if="certDetails.uuid && isValid" :details="certDetails" @reset="resetVerification" @copyLink="shareValidationLink" />

      <div v-else-if="certDetails.uuid && !isValid" class="mx-auto max-w-[760px] rounded-xl border border-black/[0.06] bg-white p-8 shadow-[0_2px_12px_-4px_rgba(16,24,32,0.06)] sm:p-10">
        <h2 class="text-[22px] font-semibold tracking-[-0.03em] text-[#101820]">Sertifikat tidak ditemukan</h2>
        <p class="mt-3 text-[15px] leading-[1.7] text-[#354B60]">
          Kode <code class="rounded-lg bg-[#FEE2E2] px-2 py-0.5 font-mono text-[13px] text-[#B91C1C]">{{ certDetails.uuid }}</code>
          {{ serverReason || "tidak terdaftar atau sudah kedaluwarsa." }}
        </p>
        <button type="button" @click="resetVerification" class="mt-7 inline-flex h-9 cursor-pointer items-center rounded-lg bg-[#101820] px-4 text-[13.5px] font-semibold text-[#F0F5F7] transition-colors duration-200 hover:bg-[#27323F] focus:outline-none focus-visible:ring-2 focus-visible:ring-[#354B60] focus-visible:ring-offset-2">Periksa kode lain</button>
      </div>

      <div v-else-if="isInvoiceMode" class="mx-auto max-w-[760px] rounded-xl border border-black/[0.06] bg-white p-8 shadow-[0_2px_12px_-4px_rgba(16,24,32,0.06)] sm:p-10">
        <h2 class="text-[22px] font-semibold tracking-[-0.03em] text-[#101820]">Verifikasi Invoice Pembayaran</h2>
        <div v-if="invoiceLoading" class="mt-4 animate-pulse space-y-2" role="status" aria-label="Memeriksa invoice">
          <div class="h-4 w-3/4 rounded bg-[#EAECEF]" />
          <div class="h-4 w-1/2 rounded bg-[#F4F5F7]" />
        </div>
        <p v-else-if="invoiceInfo" class="mt-3 text-[15px] leading-[1.7] text-[#354B60]">
          Invoice <code class="rounded-lg bg-[#F4F5F7] px-2 py-0.5 font-mono text-[13px] text-[#354B60]">{{ invoiceOrderId }}</code>
          berstatus <strong class="text-[#101820]">{{ invoiceInfo.status }}</strong> ({{ invoiceInfo.package_name }}, Rp {{ Number(invoiceInfo.gross_amount || 0).toLocaleString("id-ID") }}, akun {{ invoiceInfo.customer_email }}).
        </p>
        <p v-else class="mt-3 text-[15px] leading-[1.7] text-[#354B60]">
          Invoice <code class="rounded-lg bg-[#FEE2E2] px-2 py-0.5 font-mono text-[13px] text-[#B91C1C]">{{ invoiceOrderId || "-" }}</code>
          tidak ditemukan pada catatan pembayaran resmi.
        </p>
        <button type="button" @click="resetVerification" class="mt-7 inline-flex h-9 cursor-pointer items-center rounded-lg bg-[#101820] px-4 text-[13.5px] font-semibold text-[#F0F5F7] transition-colors duration-200 hover:bg-[#27323F] focus:outline-none focus-visible:ring-2 focus-visible:ring-[#354B60] focus-visible:ring-offset-2">Periksa sertifikat lain</button>
      </div>

      <VerifyHowItWorks v-else />
      </Transition>
    </div>
  </div>
</template>
