from __future__ import annotations

import re
from typing import Any

from app.engine.scoring_policy import compute_similarity_score
from app.engine.tier3_patterns import detect_sentence_ai_signals
from app.models.audit import AuditReport, AuditSentence
from app.services.local_similarity_check import measure_paraphrase_similarity
from app.services.paraphrase_rescore import _recompute_tier_score, _update_heatmap_annotations

_TIER_COLOR = {"T1": "RED", "T2": "ORANGE", "T3": "YELLOW"}


def _norm(text: str) -> str:
    return " ".join((text or "").split())


def _active_text(s: AuditSentence) -> str:
    return (s.current_text or "").strip() if getattr(s, "is_modified", False) else (s.current_text or s.sentence_text or "").strip()


def _matches_cand(cand: str, target_norm: str) -> bool:
    if not cand:
        return False
    if cand == target_norm or (len(cand) >= 6 and cand in target_norm) or (len(target_norm) >= 6 and target_norm in cand):
        return True
    return bool(re.search(rf"(?<!\w){re.escape(cand)}(?!\w)", target_norm))


def _find_matching_sentences(target_text: str, all_sentences: list[AuditSentence], check_original: bool = False) -> list[AuditSentence]:
    target_norm = _norm(target_text)
    if not target_norm:
        return []
    ordered = sorted(all_sentences, key=lambda s: int(getattr(s, "sentence_index", 0) or 0))
    matched = [
        s for s in ordered
        if any(_matches_cand(_norm(t), target_norm) for t in ([_active_text(s), s.sentence_text or ""] if check_original else [_active_text(s)]))
    ]
    if matched:
        return matched
    t_words = set(target_norm.lower().split())
    if len(t_words) < 3:
        return []
    return [s for s in ordered if len(cw := set(_norm(_active_text(s)).lower().split())) >= 3 and (len(t_words & cw) / len(cw)) >= 0.65]


def _tag_unlinked_annotations(annotations: list[Any], matched: list[AuditSentence], old_text: str) -> list[Any]:
    old_norm, primary_sid = _norm(old_text), str(matched[0].id)
    spans = [(int(getattr(s, "start_char", 0) or 0), int(getattr(s, "end_char", 0) or 0), str(s.id)) for s in matched]
    out: list[Any] = []
    for raw in annotations:
        if not isinstance(raw, dict):
            out.append(raw)
            continue
        item = dict(raw)
        if not item.get("sentence_id"):
            start = int(item.get("start", -1))
            hit = next((sid for lo, hi, sid in spans if lo <= start < max(hi, lo + 1)), None)
            if not hit and (snip := _norm(str(item.get("text_snippet") or ""))) and snip in old_norm:
                hit = primary_sid
            if hit:
                item["sentence_id"] = hit
        out.append(item)
    return out


def rescore_edited_block(old_text: str, new_text: str, all_sentences: list[AuditSentence], report: AuditReport | None) -> dict[str, Any]:
    """Menyelaraskan kalimat audit serta menghitung ulang skor laporan setelah blok OOXML disunting."""
    matched = _find_matching_sentences(old_text, all_sentences)
    if not matched:
        return {"updated_sentence_ids": [], "new_composite_score": float(report.score_composite or 0.0) if report else 0.0}
    primary = matched[0]
    scope_sims = {s.id: float(s.similarity_score or 0.0) for s in matched}
    scope_matches = {s.id: s.match_type for s in matched}
    old_start, last_idx = int(getattr(primary, "start_char", 0) or 0), getattr(matched[-1], "sentence_index", None)
    old_joined = " ".join(_active_text(s) for s in matched if _active_text(s)).strip() or old_text
    delta = len(new_text) - len(old_joined)

    sim = measure_paraphrase_similarity(old_joined, new_text)
    new_sim = round(min(100.0, max(0.0, max(sim["lexical_overlap_pct"], sim["word_overlap_pct"]))), 2)
    signals = detect_sentence_ai_signals(new_text)
    if all(scope_matches[s.id] in ("NONE", "RESOLVED_GREEN") and scope_sims[s.id] == 0.0 for s in matched):
        new_sim = 0.0
    elif all(scope_matches[s.id] == "YELLOW" for s in matched):
        new_sim = round(0.0 if not signals else min(max(scope_sims.values(), default=0.0), max(sc for _, sc, _ in signals) * 100.0), 2)

    primary.current_text, primary.is_modified, primary.match_type = new_text, True, "RESOLVED_GREEN"
    primary.similarity_score, primary.embedding = new_sim, None
    if delta != 0 and getattr(primary, "end_char", None) is not None:
        primary.end_char = old_start + len(new_text)
    scope_ids = {s.id for s in matched}
    for other in matched[1:]:
        other.current_text, other.is_modified, other.match_type, other.similarity_score, other.embedding = "", True, "RESOLVED_GREEN", 0.0, None
    if delta != 0:
        for s in all_sentences:
            s_idx = getattr(s, "sentence_index", None)
            if s.id not in scope_ids and ((s_idx > last_idx) if (last_idx is not None and s_idx is not None) else ((s.start_char or 0) > old_start)):
                s.start_char, s.end_char = int(s.start_char or 0) + delta, int(s.end_char or 0) + delta

    if report is not None and any(getattr(report, c, None) is not None for c in ("score_lexical", "score_semantic", "score_stylometric")):
        new_lex = _recompute_tier_score(float(report.score_lexical or 0.0), "RED", matched, scope_sims, scope_matches, new_sim if any(scope_matches[s.id] == "RED" for s in matched) else 0.0, all_sentences)
        new_sem = _recompute_tier_score(float(report.score_semantic or 0.0), "ORANGE", matched, scope_sims, scope_matches, new_sim if any(scope_matches[s.id] == "ORANGE" for s in matched) else 0.0, all_sentences)
        new_sty = _recompute_tier_score(float(report.score_stylometric or 0.0), "YELLOW", matched, scope_sims, scope_matches, new_sim if any(scope_matches[s.id] == "YELLOW" for s in matched) else 0.0, all_sentences)
        report.score_lexical, report.score_semantic, report.score_stylometric = new_lex, new_sem, new_sty
        old_comp = float(report.score_composite) if report.score_composite is not None else None
        computed_comp = compute_similarity_score(new_lex, new_sem)
        new_comp = min(old_comp, computed_comp) if old_comp is not None else computed_comp
    else:
        scores = [new_sim if s.id == primary.id else (0.0 if s.match_type == "NONE" else float(s.similarity_score or 0.0)) for s in all_sentences] if all_sentences else [new_sim]
        new_comp = round(sum(scores) / max(len(scores), 1), 2)
    if report is not None:
        report.score_composite = new_comp
        if report.heatmap_annotations:
            tagged = _tag_unlinked_annotations(report.heatmap_annotations, matched, old_joined)
            report.heatmap_annotations = _update_heatmap_annotations(tagged, primary.id, {str(sid) for sid in scope_ids}, old_start, new_text, delta, new_sim, not signals, "OOXML_BLOCK")
    return {"updated_sentence_ids": [str(s.id) for s in matched], "new_composite_score": float(report.score_composite or 0.0) if report else new_comp}


def reset_sentences_for_text(report: AuditReport, all_sentences: list[AuditSentence], target_text: str | None = None) -> None:
    """Memulihkan teks kalimat hasil audit dan membersihkan penanda edit pada anotasi."""
    targets = list(all_sentences) if target_text is None else _find_matching_sentences(target_text, all_sentences, check_original=True)
    target_ids = {str(s.id) for s in targets}
    tier_by_sid = {str(a.get("sentence_id")): _TIER_COLOR[a["tier"]] for a in (getattr(report, "heatmap_annotations", None) or []) if isinstance(a, dict) and a.get("sentence_id") and a.get("tier") in _TIER_COLOR}
    for s in targets:
        if getattr(s, "is_modified", False) or s.current_text != s.sentence_text:
            s.current_text, s.is_modified, s.embedding = s.sentence_text, False, None
            if s.match_type == "RESOLVED_GREEN" and str(s.id) in tier_by_sid:
                s.match_type = tier_by_sid[str(s.id)]
    if report is not None and getattr(report, "heatmap_annotations", None):
        target_norm, cleaned = _norm(target_text or ""), []
        for raw in report.heatmap_annotations:
            item = dict(raw) if isinstance(raw, dict) else raw
            if isinstance(item, dict):
                sid = str(item.get("sentence_id")) if item.get("sentence_id") else None
                if target_text is None or (sid and sid in target_ids) or (not sid and (snip := _norm(str(item.get("text_snippet") or ""))) and snip in target_norm):
                    item.pop("user_edited", None)
                    item.pop("recheck", None)
                    if item.get("color") == "RESOLVED_GREEN" and item.get("tier") in _TIER_COLOR:
                        item["color"] = _TIER_COLOR[item["tier"]]
            cleaned.append(item)
        report.heatmap_annotations = cleaned
