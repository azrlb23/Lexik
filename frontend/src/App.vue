<script setup lang="ts">
import { computed, onMounted } from "vue";
import { useRoute } from "vue-router";
import Navbar from "./components/Navbar.vue";
import Footer from "./components/Footer.vue";
import LandingBackdrop from "./components/landing/LandingBackdrop.vue";
import NordicContourBackdrop from "./components/common/NordicContourBackdrop.vue";
import { ToastContainer, WelcomeModal } from "./components/common";
import { useAuthStore } from "./stores/auth";

const route = useRoute();
const authStore = useAuthStore() as ReturnType<typeof useAuthStore> & {
  welcomeName?: string | null;
  consumeWelcome?: () => void;
};

// Halaman autentikasi bersifat standalone (tanpa navbar capsule & footer global).
const isStandalonePage = computed(() => {
  return (
    Boolean(route.meta.isStandalone) ||
    route.path.startsWith("/login") ||
    route.path.startsWith("/register") ||
    route.path.startsWith("/forgot-password") ||
    route.path.startsWith("/reset-password") ||
    route.path.startsWith("/onboarding") ||
    route.path.startsWith("/auth/callback")
  );
});

const backdropVariant = computed(() => route.meta.backdrop);
const isNordic = computed(() => backdropVariant.value === "nordic");
const isLanding = computed(() => Boolean(backdropVariant.value) && !isNordic.value);
const landingVariant = computed<"home" | "page" | "auth" | undefined>(() =>
  backdropVariant.value === "nordic" ? undefined : backdropVariant.value,
);

const isWelcomeOpen = computed(() => {
  return Boolean(authStore.welcomeName) && !isStandalonePage.value;
});

function handleCloseWelcome() {
  if (typeof authStore.consumeWelcome === "function") {
    authStore.consumeWelcome();
  }
}

onMounted(() => {
  if (authStore.isAuthenticated) {
    void authStore.fetchProfile();
  }
});
</script>

<template>
  <div
    class="flex flex-col min-h-screen tracking-tight relative"
    :class="[
      isNordic
        ? `bg-white text-[#101820] font-['Helvetica_Neue',Helvetica,Inter,system-ui,sans-serif]`
        : isLanding
          ? 'bg-[#F2F2F4] text-[#0B0F19] font-sans'
          : isStandalonePage
            ? 'bg-white text-[#0B0F19] font-sans'
            : 'bg-[#F6F7F9] text-[#0B0F19] font-sans'
    ]"
  >
    <LandingBackdrop v-if="isLanding" :variant="landingVariant" />
    <NordicContourBackdrop v-if="isNordic" />
    <div v-if="!isStandalonePage && !isLanding && !isNordic" class="fixed inset-0 pointer-events-none z-0 overflow-hidden" aria-hidden="true">
      <div class="absolute -top-[12%] -right-[6%] w-[560px] h-[560px] rounded-full bg-[#14B8A6] opacity-[0.16] blur-[110px]" />
      <div class="absolute top-[32%] -left-[8%] w-[520px] h-[520px] rounded-full bg-[#38BDF8] opacity-[0.14] blur-[110px]" />
      <div class="absolute top-[72%] -right-[4%] w-[480px] h-[480px] rounded-full bg-[#6366F1] opacity-[0.11] blur-[110px]" />
    </div>

    <Navbar v-if="!isStandalonePage" />
    <main
      :class="
        isStandalonePage
          ? 'flex-grow min-h-screen p-0 relative z-10'
          : isNordic
            ? 'flex-grow pt-[82px] relative z-10'
            : 'flex-grow pt-[92px] relative z-10'
      "
    >
      <router-view v-slot="{ Component }">
        <Transition name="page" mode="out-in">
          <component :is="Component" />
        </Transition>
      </router-view>
    </main>
    <Footer v-if="route.path === '/'" class="relative z-10" />
    <ToastContainer />
    <WelcomeModal
      :is-open="isWelcomeOpen"
      :name="authStore.welcomeName || 'Pengguna'"
      :role="authStore.role"
      @close="handleCloseWelcome"
    />
  </div>
</template>
