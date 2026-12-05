import { apiClient } from "./api";

import type { ApplyParaphraseResponseData, ParaphraseResponseData, ParaphraseVariation } from "./chatTypes";

export type { ApplyParaphraseResponseData, ParaphraseResponseData, ParaphraseVariation };

export const chatService = {
  async paraphrase(
    sentenceId: string,
    mode: "SENTENCE" | "PARAGRAPH" | "FULL_PAGE" = "SENTENCE",
    preferredEngine: string = "auto"
  ) {
    const res = await apiClient.post<{ data: ParaphraseResponseData }>("/chat/paraphrase", {
      sentence_id: sentenceId,
      mode,
      preferred_engine: preferredEngine,
    }, { timeout: 90000 });
    return res.data.data;
  },

  async applyParaphrase(
    sentenceId: string,
    selectedText: string,
    mode: "SENTENCE" | "PARAGRAPH" | "FULL_PAGE" = "SENTENCE"
  ) {
    const res = await apiClient.post<{ data: ApplyParaphraseResponseData }>("/chat/apply-paraphrase", {
      sentence_id: sentenceId,
      selected_text: selectedText,
      mode,
    }, { timeout: 90000 });
    return res.data.data;
  },
};
