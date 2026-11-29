from __future__ import annotations

from typing import Any

WEB_UNAVAILABLE_MARK = "WEB_SCAN_UNAVAILABLE:"

COVERAGE_FULL = "FULL"
COVERAGE_QUICK = "QUICK"
COVERAGE_PARTIAL = "PARTIAL"

_QUICK_NOTE = (
    "Pindai cepat: hanya kecocokan kata terhadap pembanding internal. Kesamaan makna dan pemindaian web "
    "tidak dilakukan, sehingga skor ini belum mewakili pemeriksaan penuh."
)
_PARTIAL_NOTE = (
    "Pemindaian web tidak tersedia saat pemeriksaan ini berjalan, sehingga skor hanya mencakup pembanding internal. "
    "Seluruh token sudah dikembalikan. Jalankan pemeriksaan ulang untuk hasil lengkap."
)


def coverage_of(task: Any) -> str:
    """Cakupan pemeriksaan: FULL, QUICK (pindai cepat), atau PARTIAL (pemindaian web gagal)."""
    if task is None:
        return COVERAGE_FULL
    if (getattr(task, "audit_depth", "FULL") or "FULL") == "TIER1_ONLY":
        return COVERAGE_QUICK
    if str(getattr(task, "error_message", "") or "").startswith(WEB_UNAVAILABLE_MARK):
        return COVERAGE_PARTIAL
    return COVERAGE_FULL


def coverage_note(coverage: str) -> str | None:
    return {COVERAGE_QUICK: _QUICK_NOTE, COVERAGE_PARTIAL: _PARTIAL_NOTE}.get(coverage)


def edited_unverified_count(annotations: Any) -> int:
    """Kalimat pengganti yang hanya diperiksa ulang terhadap pembanding internal (tanpa pemindaian web)."""
    return sum(
        1 for a in annotations or []
        if isinstance(a, dict) and a.get("user_edited") and a.get("text_snippet") and a.get("recheck") != "FULL"
    )


def edited_sentence_count(annotations: Any) -> int:
    """Jumlah kalimat yang diganti pengguna lewat fitur Pakai parafrase."""
    return sum(1 for a in annotations or [] if isinstance(a, dict) and a.get("user_edited") and a.get("text_snippet"))
