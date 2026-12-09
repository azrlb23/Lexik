import { reactive } from "vue";
import { chatService, type ParaphraseVariation } from "../services/chatService";
import { friendlyChatError } from "../utils/errorMessage";

export interface RecheckStatus {
  plagiarismPassed: boolean;
  aiWarning: boolean;
  aiReason?: string | null;
}

export interface ParaphraseEntry {
  busy: boolean;
  applyingId: string | number | null;
  error: string;
  variations: ParaphraseVariation[];
  recheckStatus: RecheckStatus | null;
}

const MAX_ENTRIES = 50;
const entries = reactive<Record<string, ParaphraseEntry>>({});
const keyOrder: string[] = [];

function defaultEntry(): ParaphraseEntry {
  return { busy: false, applyingId: null, error: "", variations: [], recheckStatus: null };
}

export function clearParaphraseState() {
  for (const k of Object.keys(entries)) delete entries[k];
  keyOrder.length = 0;
}

function getEntry(key: string): ParaphraseEntry {
  if (entries[key]) return entries[key];
  while (keyOrder.length >= MAX_ENTRIES) {
    const oldest = keyOrder.shift();
    if (oldest !== undefined) delete entries[oldest];
  }
  keyOrder.push(key);
  entries[key] = defaultEntry();
  return entries[key];
}

async function runGenerate(sentenceId: string, key: string, onProfileRefresh?: () => void) {
  const entry = getEntry(key);
  if (!sentenceId || entry.busy) return;
  if (entry.variations.length) return;
  entry.busy = true;
  entry.error = "";
  try {
    const res = await chatService.paraphrase(sentenceId, "SENTENCE");
    entry.variations = res.variations;
    onProfileRefresh?.();
  } catch (err: any) {
    entry.error = friendlyChatError(err);
  } finally {
    entry.busy = false;
  }
}

async function runApply(
  sentenceId: string,
  key: string,
  text: string,
  selectedHtml: string | undefined,
  optionId: string | number
) {
  const entry = getEntry(key);
  if (!sentenceId || !text.trim() || entry.applyingId !== null) return null;
  entry.applyingId = optionId;
  entry.error = "";
  entry.recheckStatus = null;
  try {
    const res = await chatService.applyParaphrase(sentenceId, text, "SENTENCE", selectedHtml);
    entry.recheckStatus = {
      plagiarismPassed: res.plagiarism_passed ?? true,
      aiWarning: res.ai_warning ?? false,
      aiReason: res.ai_reason,
    };
    entry.variations = [];
    return { appliedText: res.current_text || text, newCompositeScore: res.new_composite_score };
  } catch (err: any) {
    entry.error = friendlyChatError(err);
    return null;
  } finally {
    entry.applyingId = null;
  }
}

export function useParaphraseState() {
  return { getEntry, runGenerate, runApply, clearParaphraseState };
}
