from __future__ import annotations

import math
from collections import Counter
from typing import Any

LEXICAL_SIMILARITY_WEIGHT = 1.0
SEMANTIC_SIMILARITY_WEIGHT = 0.85
SINGLE_SOURCE_REVIEW_PCT = 5.0
SINGLE_SOURCE_REVISE_PCT = 20.0
VERBATIM_COUNT_TRIGGER = 5
VERBATIM_MIN_SIM = 0.95


def sanitize_score_value(val: Any) -> float:
    """Convert value to a bounded float score in [0.0, 100.0] rounded to 2 decimals."""
    try:
        f = float(val)
        return 0.0 if math.isnan(f) or math.isinf(f) else round(min(100.0, max(0.0, f)), 2)
    except (TypeError, ValueError):
        return 0.0


def compute_similarity_score(
    score_lexical: float,
    score_semantic: float,
    w_lexical: float = LEXICAL_SIMILARITY_WEIGHT,
    w_semantic: float = SEMANTIC_SIMILARITY_WEIGHT,
) -> float:
    """Compute bounded composite similarity score from lexical and semantic tiers."""
    return sanitize_score_value(
        w_lexical * sanitize_score_value(score_lexical)
        + w_semantic * sanitize_score_value(score_semantic)
    )


def evaluate_verdict(
    score_composite: float,
    matched_sources: list[dict[str, Any]] | None = None,
    heatmap_annotations: list[dict[str, Any]] | None = None,
) -> tuple[str, str]:
    """Return Indonesian verdict label and hex color based on composite score and source triggers."""
    score = sanitize_score_value(score_composite)
    max_single_source = max(
        (float(s.get("contribution_pct") or 0.0) for s in (matched_sources or [])),
        default=0.0,
    )
    counts: Counter[str] = Counter()
    for a in heatmap_annotations or []:
        if a.get("tier") != "T1" or a.get("color") == "RESOLVED_GREEN":
            continue
        sim = float(a.get("similarity") or 0.0)
        sim_norm = sim / 100.0 if sim > 1.0 else sim
        if sim_norm >= VERBATIM_MIN_SIM:
            counts[str(a.get("source_title") or "__unknown__")] += 1
    max_verbatim = max(counts.values(), default=0)

    if score > 40.0 or max_single_source >= SINGLE_SOURCE_REVISE_PCT:
        return ("Memerlukan Revisi", "#B91C1C")
    if (
        score > 20.0
        or max_single_source >= SINGLE_SOURCE_REVIEW_PCT
        or max_verbatim >= VERBATIM_COUNT_TRIGGER
    ):
        return ("Perlu Tinjauan Lanjutan", "#B45309")
    return ("Memenuhi Standar Orisinalitas", "#047857")
