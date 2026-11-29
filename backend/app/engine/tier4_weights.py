from __future__ import annotations


def normalize_weights(w_lexical: float, w_semantic: float, w_stylometric: float) -> tuple[float, float, float]:
    wl = max(0.0, float(w_lexical))
    ws = max(0.0, float(w_semantic))
    wt = max(0.0, float(w_stylometric))
    total = wl + ws + wt
    if total <= 0.0:
        return 0.50, 0.35, 0.15
    return wl / total, ws / total, wt / total
