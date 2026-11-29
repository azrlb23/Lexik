from __future__ import annotations

from typing import Any

from fastapi import HTTPException, status

from app.services.audit_coverage import (
    COVERAGE_PARTIAL, coverage_note, coverage_of, edited_sentence_count, edited_unverified_count,
)

PARTIAL_BLOCK_DETAIL = (
    "COVERAGE_001: Sertifikat resmi hanya diterbitkan setelah pemindaian web berhasil. "
    "Jalankan pemeriksaan ulang saat layanan pemindaian tersedia."
)


def mask_person_name(full_name: str | None) -> str:
    """Menyamarkan nama untuk halaman publik: nama depan lengkap dan inisial nama berikutnya."""
    parts = (full_name or "").split()
    if not parts:
        return "Pengguna VeriText"
    initials = [p[0].upper() + "." for p in parts[1:2]]
    return " ".join([parts[0], *initials])


def coverage_fields(task: Any, annotations: Any) -> dict[str, Any]:
    cov = coverage_of(task)
    return {"coverage": cov, "coverage_note": coverage_note(cov), "edited_sentences": edited_sentence_count(annotations),
            "edited_unverified": edited_unverified_count(annotations)}


def apply_coverage(data: Any, report: Any) -> None:
    """Menambahkan cakupan pemeriksaan ke respons laporan."""
    for key, value in coverage_fields(getattr(report, "audit_task", None), report.heatmap_annotations).items():
        setattr(data, key, value)


def ensure_certificate_allowed(report: Any) -> dict[str, Any]:
    """Menahan sertifikat bila pemindaian web gagal; mengembalikan catatan cakupan untuk dicetak."""
    fields = coverage_fields(getattr(report, "audit_task", None), report.heatmap_annotations)
    if fields["coverage"] == COVERAGE_PARTIAL:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=PARTIAL_BLOCK_DETAIL)
    return fields
