import { nextTick, onUnmounted, watch, type Ref } from "vue";

export function useModalA11y(open: Ref<boolean>, containerRef: Ref<HTMLElement | null>, onClose: () => void) {
  let prevFocus: HTMLElement | null = null;
  let prevOverflow = "";
  let locked = false;

  function onKeydown(e: KeyboardEvent) {
    if (!open.value) return;
    if (e.key === "Escape") {
      e.preventDefault();
      onClose();
      return;
    }
    if (e.key !== "Tab" || !containerRef.value) return;
    const focusables = Array.from(
      containerRef.value.querySelectorAll<HTMLElement>(
        'a[href], button:not([disabled]), input:not([disabled]), select:not([disabled]), textarea:not([disabled]), [tabindex]:not([tabindex="-1"])'
      )
    );
    if (!focusables.length) return;
    const first = focusables[0];
    const last = focusables[focusables.length - 1];
    if (e.shiftKey && document.activeElement === first) {
      e.preventDefault();
      last.focus();
    } else if (!e.shiftKey && document.activeElement === last) {
      e.preventDefault();
      first.focus();
    }
  }

  function cleanup() {
    if (!locked) return;
    locked = false;
    document.removeEventListener("keydown", onKeydown);
    document.body.style.overflow = prevOverflow;
    prevFocus?.focus?.();
    prevFocus = null;
  }

  watch(open, async (isOpen) => {
    if (isOpen) {
      locked = true;
      prevFocus = document.activeElement as HTMLElement | null;
      prevOverflow = document.body.style.overflow;
      document.body.style.overflow = "hidden";
      document.addEventListener("keydown", onKeydown);
      await nextTick();
      const target = containerRef.value?.querySelector<HTMLElement>('button:not([disabled]), [tabindex]:not([tabindex="-1"])');
      (target || containerRef.value)?.focus?.();
    } else {
      cleanup();
    }
  }, { immediate: true });

  onUnmounted(cleanup);
}
