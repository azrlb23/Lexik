import { watch, type Ref } from "vue";
import type { RouteLocationNormalizedLoaded } from "vue-router";

/** Membuka kalimat tertentu di ruang kerja bila alamat memuat ?sentence=<id> (tautan langsung ke kalimat). */
export function useSentenceDeepLink<T extends { sentence_id?: string | null }>(
  route: RouteLocationNormalizedLoaded,
  annotations: Ref<T[]>,
  selected: Ref<T | null>,
  drawerOpen: Ref<boolean>,
) {
  watch([() => route.query.sentence, annotations], ([sid]) => {
    if (typeof sid !== "string" || !sid) return;
    const hit = annotations.value.find((a) => a.sentence_id === sid);
    if (hit && selected.value?.sentence_id !== sid) {
      selected.value = hit;
      drawerOpen.value = true;
    }
  });
}
