import { getCurrentInstance, onUnmounted, ref } from "vue";

export interface PollingOptions {
  intervalMs?: number;
  immediate?: boolean;
  maxErrors?: number;
}

export function usePolling(
  callback: () => Promise<boolean | void> | boolean | void,
  options: PollingOptions = {}
) {
  const { intervalMs = 2000, immediate = true, maxErrors = 5 } = options;
  const isPolling = ref(false);
  let timerId: ReturnType<typeof setTimeout> | null = null;
  let inFlight = false;
  let errCount = 0;
  let runSeq = 0;

  function scheduleNext(seq: number) {
    if (!isPolling.value || seq !== runSeq) return;
    const delay = errCount > 0 ? Math.min(intervalMs * 4, intervalMs * 2 ** (errCount - 1)) : intervalMs;
    timerId = setTimeout(() => {
      void executeStep(seq);
    }, delay);
  }

  async function executeStep(seq: number) {
    if (!isPolling.value || seq !== runSeq || inFlight) return;
    inFlight = true;
    try {
      const shouldStop = await callback();
      errCount = 0;
      if (shouldStop === true) {
        stop();
        return;
      }
    } catch (err: unknown) {
      const status = (err as { response?: { status?: number } })?.response?.status;
      errCount += 1;
      if (status === 401 || status === 404 || errCount >= maxErrors) {
        stop();
        return;
      }
    } finally {
      inFlight = false;
    }
    scheduleNext(seq);
  }

  function start() {
    if (isPolling.value) return;
    isPolling.value = true;
    errCount = 0;
    const seq = ++runSeq;
    if (immediate) {
      void executeStep(seq);
    } else {
      scheduleNext(seq);
    }
  }

  function stop() {
    runSeq += 1;
    if (timerId !== null) {
      clearTimeout(timerId);
      timerId = null;
    }
    isPolling.value = false;
  }

  if (getCurrentInstance()) {
    onUnmounted(() => stop());
  }

  return { isPolling, start, stop };
}
