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
  new_composite_score?: number;
  is_modified: boolean;
  plagiarism_passed?: boolean;
  ai_warning?: boolean;
  ai_reason?: string | null;
}
