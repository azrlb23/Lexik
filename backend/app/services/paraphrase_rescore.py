from __future__ import annotations

from typing import Any

from app.models.audit import AuditSentence


def _recompute_tier_score(
    old_score: float, target_match: str, scope_sentences: list[AuditSentence],
    scope_sims: dict[Any, float], scope_matches: dict[Any, str | None],
    residual: float, all_sentences: list[AuditSentence],
) -> float:
    scope_ids = {s.id for s in scope_sentences}
    scope_total = sum(scope_sims[s.id] for s in scope_sentences if scope_matches[s.id] == target_match)
    if scope_total <= 0.0 or old_score <= 0.0:
        return round(old_score, 2)
    other_total = sum(
        float(s.similarity_score or 0.0) for s in all_sentences
        if s.id not in scope_ids and s.match_type == target_match
    )
    prev_total = other_total + scope_total
    if prev_total <= 0.0:
        return round(old_score, 2)
    clamped = min(float(residual), scope_total)
    new_val = old_score * max(0.0, prev_total - scope_total + clamped) / prev_total
    return round(min(100.0, max(0.0, new_val)), 2)


def _update_heatmap_annotations(
    annotations: list[Any], sentence_id: Any, scope_ids: set[str],
    old_start: int, selected_text: str, delta: int, new_sim: float, clear_ai: bool, recheck_level: str | None = None,
) -> list[dict[str, Any]]:
    updated: list[dict[str, Any]] = []
    sid_str = str(sentence_id)
    for raw in annotations:
        if not isinstance(raw, dict):
            updated.append(raw)
            continue
        item = dict(raw)
        item_sid = str(item.get("sentence_id")) if item.get("sentence_id") else None
        item_start = int(item.get("start", -1))
        is_primary = (item_sid == sid_str) or (item_sid is None and item_start == old_start)
        is_absorbed = item_sid is not None and item_sid in scope_ids and not is_primary
        if is_primary or is_absorbed:
            item["color"] = "RESOLVED_GREEN"
            item["user_edited"] = True
            if is_primary:
                item["recheck"] = recheck_level
            item["text_snippet"] = selected_text if is_primary else ""
            item["similarity"] = new_sim if is_primary else 0.0
            if clear_ai:
                for key in ("ai_flag", "ai_reason", "ai_score", "reason"):
                    item.pop(key, None)
            if is_primary and delta != 0 and "end" in item:
                item["end"] = int(item["end"]) + delta
        elif delta != 0 and item_start > old_start:
            item["start"] = item_start + delta
            if "end" in item:
                item["end"] = int(item["end"]) + delta
        updated.append(item)
    return updated
