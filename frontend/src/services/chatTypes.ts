export interface ChatCitation {
  key: string;
  document_id?: string | null;
  document_title?: string | null;
  report_id?: string | null;
  sentence_id?: string | null;
  excerpt: string;
}

export interface ChatReference {
  line: string;
  text: string;
  status: "VERIFIED" | "UNVERIFIED" | "MISMATCHED_DOI" | "UNKNOWN";
  reason: string;
  url?: string | null;
  title?: string | null;
}

export interface ParaphraseVariation {
  option_id: number;
  style: string;
  text: string;
  predicted_score: number;
  source_overlap_pct?: number | null;
  similar_to_source?: boolean;
}

export interface ParaphraseResponseData {
  sentence_id: string;
  mode: string;
  variations: ParaphraseVariation[];
  active_engine: string;
}

export interface ApplyParaphraseResponseData {
  sentence_id: string;
  current_text: string;
  match_type: string;
  new_similarity: number;
  new_composite_score: number;
  is_modified: boolean;
}

export interface ChatMessageResponseData {
  message_id: string;
  session_id: string;
  role: string;
  content: string;
  active_engine: string;
  ai_trial_remaining: number;
  balance: number;
  ai_chat_allowance_remaining: number;
  citations?: ChatCitation[];
  references?: ChatReference[];
}

export interface ChatSessionItem {
  id: string;
  title: string;
  document_ids: string[];
  last_message: string | null;
  message_count: number;
  updated_at: string;
}

export interface ChatHistoryItem {
  id: string;
  role: "USER" | "ASSISTANT";
  content: string;
  created_at: string;
  citations?: ChatCitation[];
  references?: ChatReference[];
}

export interface PrioritySentenceItem {
  sentence_id: string;
  text: string;
  match_type: string;
  similarity_score: number;
  source_title?: string | null;
}

export interface PrioritySentencesData { audit_task_id: string; report_id?: string | null; items: PrioritySentenceItem[]; }
export interface CheckSimilarityResult { lexical_overlap_pct: number; word_overlap_pct: number; is_improved: boolean; }
