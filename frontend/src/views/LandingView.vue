<script setup lang="ts">
import {
  HeroSection,
  DashboardShowcaseWindow,
  CorpusShowcaseSection,
  PipelineTiersGrid,
  FaqSection,
  CallToActionSection,
} from "../components/landing";
</script>

<template>
  <div class="overflow-x-clip space-y-12 sm:space-y-16 py-4 sm:py-6">
    <!-- 1. Hero Section Sesuai build_landing.py:seg_nav_hero() -->
    <HeroSection />

    <!-- 2. Laporan Diagnostik Interaktif Sesuai build_landing.py:seg_report() -->
    <DashboardShowcaseWindow />

    <!-- 2b. Basis Korpus Ilmiah Terbuka & Terindeks -->
    <CorpusShowcaseSection />

    <!-- 3. Tiga Lapis Pemeriksaan Sesuai build_landing.py:seg_how() -->
    <PipelineTiersGrid />

    <!-- 4. Pertanyaan Yang Sering Ditanyakan -->
    <FaqSection />

    <!-- 5. Call To Action Sesuai build_landing.py:seg_cta_short() -->
    <CallToActionSection />
  </div>
</template>
