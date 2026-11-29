from __future__ import annotations

MIN_VALID_SENTENCES_FOR_T3 = 5


def calibrated_burstiness_factor(burstiness: float, threshold: float = 0.20) -> float:
    """Pemetaan burstiness terkalibrasi: prosa manusia (-0.25..0.20) tetap rendah, ritme robotik (<-0.25) naik tajam."""
    if burstiness >= threshold:
        return 0.0
    if burstiness >= -0.25:
        span = max(0.01, threshold + 0.25)
        return round(0.35 * ((threshold - burstiness) / span), 4)
    return round(min(1.0, 0.35 + 0.65 * ((-0.25 - burstiness) / 0.75)), 4)
