from __future__ import annotations

from typing import Any

from fastapi import HTTPException

from app.engine.scoring_policy import compute_similarity_score
from app.engine.tier3_patterns import detect_sentence_ai_signals
from app.models.audit import AuditReport, AuditSentence
from app.services.local_similarity_check import measure_paraphrase_similarity
from app.services.paraphrase_rescore import _recompute_tier_score, _update_heatmap_annotations
from app.services.paraphrase_scope import resolve_paraphrase_scope_sentences
from app.services.paraphrase_validation import source_texts_for_sentence, validate_replacement



def _active_text(sentence: AuditSentence) -> str:
    return (sentence.current_text or "") if getattr(sentence, "is_modified", False) else (sentence.current_text or sentence.sentence_text or "")


def apply_paraphrase_update(
    sentence: AuditSentence, selected_text: str, all_sentences: list[AuditSentence],
    report: AuditReport | None = None, mode: str = "SENTENCE", recheck_level: str | None = None,
) -> dict[str, Any]:
    ordered = sorted(all_sentences, key=lambda s: int(getattr(s, "sentence_index", 0) or 0))
    scope_sentences = resolve_paraphrase_scope_sentences(ordered, sentence, mode)
    if sentence not in scope_sentences:
        scope_sentences = [sentence]

    old_scope_text = " ".join(t for s in scope_sentences if (t := _active_text(s).strip())).strip() or _active_text(sentence)
    old_match, old_sim = sentence.match_type, float(sentence.similarity_score or 0.0)
    sim = measure_paraphrase_similarity(old_scope_text, selected_text)
    new_sim = round(min(100.0, max(0.0, max(sim["lexical_overlap_pct"], sim["word_overlap_pct"]))), 2)

    sources = source_texts_for_sentence(getattr(report, "heatmap_annotations", None), sentence.id, int(getattr(sentence, "start_char", 0) or 0))
    validate_replacement(old_scope_text, selected_text, sources, old_match)

    signals = detect_sentence_ai_signals(selected_text)
    if old_match == "YELLOW":
        new_sim = round(0.0 if not signals else min(old_sim, max(sc for _, sc, _ in signals) * 100.0), 2)

    scope_sims = {s.id: float(s.similarity_score or 0.0) for s in scope_sentences}
    scope_matches = {s.id: s.match_type for s in scope_sentences}
    old_start = int(getattr(sentence, "start_char", 0) or 0)
    last_idx = getattr(scope_sentences[-1], "sentence_index", None)
    delta = len(selected_text) - len(old_scope_text)

    sentence.current_text, sentence.match_type, sentence.is_modified = selected_text, "RESOLVED_GREEN", True
    sentence.embedding = None  # indeks Asisten dihitung ulang untuk teks baru
    sentence.similarity_score = new_sim
    sentence.lexical_similarity = sentence.semantic_similarity = round(new_sim / 100.0, 4)
    if delta != 0 and hasattr(sentence, "end_char") and sentence.end_char is not None:
        sentence.end_char = old_start + len(selected_text)

    scope_ids = {s.id for s in scope_sentences}
    for other in scope_sentences:
        if other.id != sentence.id:
            other.current_text, other.is_modified, other.match_type, other.similarity_score = "", True, "RESOLVED_GREEN", 0.0
            other.embedding = None

    if delta != 0:
        for s in all_sentences:
            if s.id in scope_ids:
                continue
            s_idx = getattr(s, "sentence_index", None)
            if (s_idx > last_idx) if (last_idx is not None and s_idx is not None) else ((s.start_char or 0) > old_start):
                s.start_char, s.end_char = int(s.start_char or 0) + delta, int(s.end_char or 0) + delta

    if report is not None and any(getattr(report, c, None) is not None for c in ("score_lexical", "score_semantic", "score_stylometric")):
        new_lex = _recompute_tier_score(float(report.score_lexical or 0.0), "RED", scope_sentences, scope_sims, scope_matches, new_sim if old_match == "RED" else 0.0, all_sentences)
        new_sem = _recompute_tier_score(float(report.score_semantic or 0.0), "ORANGE", scope_sentences, scope_sims, scope_matches, new_sim if old_match == "ORANGE" else 0.0, all_sentences)
        new_stylo = _recompute_tier_score(float(report.score_stylometric or 0.0), "YELLOW", scope_sentences, scope_sims, scope_matches, new_sim if old_match == "YELLOW" else 0.0, all_sentences)
        report.score_lexical, report.score_semantic, report.score_stylometric = new_lex, new_sem, new_stylo
        old_comp = float(report.score_composite) if report.score_composite is not None else None
        computed_comp = compute_similarity_score(new_lex, new_sem)
        new_comp = min(old_comp, computed_comp) if old_comp is not None else computed_comp
        report.score_composite = new_comp
    else:
        scores = [
            new_sim if s.id == sentence.id else (0.0 if s.match_type == "NONE" else float(s.similarity_score or 0.0))
            for s in all_sentences
        ] if all_sentences else [new_sim]
        new_comp = round(sum(scores) / max(len(scores), 1), 2)
        if report is not None:
            report.score_composite = new_comp

    if report is not None and report.heatmap_annotations:
        report.heatmap_annotations = _update_heatmap_annotations(
            report.heatmap_annotations, sentence.id, {str(sid) for sid in scope_ids},
            old_start, selected_text, delta, new_sim, not signals, recheck_level,
        )

    return {
        "sentence_id": sentence.id, "current_text": sentence.current_text, "match_type": "RESOLVED_GREEN",
        "new_similarity": new_sim, "new_composite_score": new_comp, "is_modified": True,
        "plagiarism_passed": True, "ai_warning": bool(signals),
        "ai_reason": (signals[0][2] if signals else None),
    }
