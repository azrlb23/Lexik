from __future__ import annotations


def normalize_weights(w_lexical: float, w_semantic: float, w_stylometric: float) -> tuple[float, float, float]:
    wl, ws, wt = max(0.0, float(w_lexical)), max(0.0, float(w_semantic)), max(0.0, float(w_stylometric))
    if wl + ws + wt <= 0.0:
        return 1.0, 0.85, 0.0
    return wl, ws, wt
