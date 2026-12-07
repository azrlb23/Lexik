<script setup lang="ts">
import { computed } from "vue";

const props = defineProps<{ distribution: Record<string, number>; loading?: boolean }>();

const ROLES = [
  { key: "FREE", label: "FREE", color: "#354B60" },
  { key: "PREMIUM", label: "PREMIUM", color: "#7394AC" },
  { key: "ADMIN", label: "ADMIN", color: "#101820" },
] as const;

const totalUsers = computed(() =>
  ROLES.reduce((sum, r) => sum + (props.distribution?.[r.key] || 0), 0)
);

const items = computed(() => {
  const total = totalUsers.value;
  return ROLES.map((r) => {
    const count = props.distribution?.[r.key] || 0;
    const pct = total > 0 ? (count / total) * 100 : 0;
    return {
      key: r.key,
      label: r.label,
      color: r.color,
      count,
      pct,
      pctText: `${pct.toFixed(1).replace(".", ",")}%`,
    };
  });
});
</script>

<template>
  <section class="rounded-xl border border-black/[0.06] bg-white p-6 shadow-[0_2px_12px_-4px_rgba(16,24,32,0.06)] sm:p-8" aria-labelledby="role-dist-title" :aria-busy="loading">
    <div class="flex items-baseline justify-between gap-4">
      <h2 id="role-dist-title" class="text-[20px] font-semibold tracking-[-0.03em] text-[#101820]">Sebaran peran</h2>
      <div v-if="loading" class="h-4 w-20 animate-pulse rounded bg-[#EAECEF]" />
      <p v-else class="text-[14px] tabular-nums text-[#354B60]">{{ `${totalUsers.toLocaleString("id-ID")} pengguna` }}</p>
    </div>

    <div v-if="loading" class="mt-4 space-y-5 animate-pulse">
      <div class="h-2 w-full rounded-full bg-[#F4F5F7]" />
      <div v-for="n in 3" :key="n" class="space-y-2">
        <div class="flex justify-between"><div class="h-4 w-20 rounded bg-[#EAECEF]" /><div class="h-4 w-16 rounded bg-[#F4F5F7]" /></div>
        <div class="h-1.5 w-full rounded-full bg-[#F4F5F7]" />
      </div>
    </div>

    <template v-else>
      <div class="mt-4 flex h-2 w-full overflow-hidden rounded-full bg-[#F4F5F7]" role="img" aria-label="Proporsi peran pengguna FREE, PREMIUM, dan ADMIN">
        <div
          v-for="item in items"
          :key="item.key"
          class="h-full transition-[width] duration-200"
          :style="{ width: `${item.pct}%`, backgroundColor: item.color }"
        />
      </div>

      <ul class="mt-6 space-y-4">
        <li v-for="item in items" :key="item.key">
          <div class="flex items-center justify-between gap-4 text-[14px]">
            <span class="inline-flex items-center gap-2 font-semibold text-[#101820]">
              <span class="h-2.5 w-2.5 rounded-full" :style="{ backgroundColor: item.color }" aria-hidden="true" />
              {{ item.label }}
            </span>
            <span class="tabular-nums text-[#354B60]">
              <strong class="font-semibold text-[#101820]">{{ item.count.toLocaleString("id-ID") }}</strong>
              <span class="ml-1.5 text-[#354B60]">({{ item.pctText }})</span>
            </span>
          </div>
          <div class="mt-1.5 h-1.5 w-full overflow-hidden rounded-full bg-[#F4F5F7]">
            <div
              class="h-full rounded-full transition-[width] duration-200"
              :style="{ width: `${item.pct}%`, backgroundColor: item.color }"
            />
          </div>
        </li>
      </ul>
    </template>
  </section>
</template>
