import { apiClient } from "./api";

import type {
  ApplyParaphraseResponseData, ChatCitation, ChatHistoryItem, ChatMessageResponseData, ChatReference, ChatSessionItem,
  CheckSimilarityResult, ParaphraseResponseData, ParaphraseVariation, PrioritySentenceItem, PrioritySentencesData,
} from "./chatTypes";

export type {
  ApplyParaphraseResponseData, ChatCitation, ChatHistoryItem, ChatMessageResponseData, ChatReference, ChatSessionItem,
  CheckSimilarityResult, ParaphraseResponseData, ParaphraseVariation, PrioritySentenceItem, PrioritySentencesData,
};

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
    });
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
    });
    return res.data.data;
  },

  async sendMessage(
    prompt: string,
    opts: { documentIds?: string[]; sessionId?: string; sentenceId?: string; preferredEngine?: string; taskMode?: string } = {}
  ) {
    const res = await apiClient.post<{ data: ChatMessageResponseData }>("/chat/message", {
      prompt,
      document_ids: opts.documentIds ?? [],
      session_id: opts.sessionId || undefined,
      sentence_id: opts.sentenceId || undefined,
      preferred_engine: opts.preferredEngine || "auto",
      task_mode: opts.taskMode || "QA_DOCUMENT",
    });
    return res.data.data;
  },

  async removeReference(messageId: string, line: string) {
    const res = await apiClient.post<{ data: ChatHistoryItem }>(`/chat/messages/${messageId}/remove-reference`, { line });
    return res.data.data;
  },

  async listSessions() {
    const res = await apiClient.get<{ data: ChatSessionItem[] }>("/chat/sessions");
    return res.data.data;
  },

  async getMessages(sessionId: string) {
    const res = await apiClient.get<{ data: ChatHistoryItem[] }>(`/chat/sessions/${sessionId}/messages`);
    return res.data.data;
  },

  async deleteSession(sessionId: string) {
    await apiClient.delete(`/chat/sessions/${sessionId}`);
  },

  async getPrioritySentences(documentId: string, limit: number = 5) {
    const res = await apiClient.get<{ data: PrioritySentencesData }>("/chat/priority-sentences", {
      params: { document_id: documentId, limit },
    });
    return res.data.data;
  },

  async checkSimilarity(originalText: string, rewrittenText: string) {
    const res = await apiClient.post<{ data: CheckSimilarityResult }>("/chat/check-similarity", {
      original_text: originalText,
      rewritten_text: rewrittenText,
    });
    return res.data.data;
  },
};
