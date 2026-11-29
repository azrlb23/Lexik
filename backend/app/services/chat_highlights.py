from __future__ import annotations

import re
from typing import Any

_HIGHLIGHT_RE = re.compile(
    r"\b(high\s?light\w*|sorot\w*|disorot\w*|ditandai|penanda|stabilo|arti warna|warna (?:merah|oranye|jingga|kuning|hijau))\b",
    re.IGNORECASE,
)
_ORDER = ("RED", "ORANGE", "YELLOW", "RESOLVED_GREEN")
_PER_COLOR = {"RED": 25, "ORANGE": 25, "YELLOW": 20, "RESOLVED_GREEN": 10}
_TITLES = {
    "RED": "Merah: kata sama dengan sumber",
    "ORANGE": "Oranye: makna sama dengan sumber",
    "YELLOW": "Kuning: pola penulisan AI atau rujukan belum terverifikasi",
    "RESOLVED_GREEN": "Hijau: sudah diperbaiki",
}
_LEGEND = (
    "Arti warna sorotan:\n"
    "- Merah: kalimat cocok dengan sumber lain hampir kata demi kata (pemeriksaan kata).\n"
    "- Oranye: maknanya sama dengan sumber walau susunan katanya berbeda (pemeriksaan makna).\n"
    "- Kuning: pola penulisan yang mirip tulisan AI, atau rujukan daftar pustaka yang belum bisa diverifikasi.\n"
    "- Hijau: kalimat yang sudah Anda ganti lewat Pakai parafrase."
)


def is_highlight_request(question: str) -> bool:
    return bool(_HIGHLIGHT_RE.search(question or ""))


def _clip(text: Any, limit: int) -> str:
    cleaned = " ".join(str(text or "").split())
    return cleaned if len(cleaned) <= limit else cleaned[: limit - 3].rstrip() + "..."


def _priority(a: dict[str, Any]) -> float:
    return float(a.get("similarity") or a.get("ai_score") or 0.0)


def build_highlight_answer(doc_title: str, report_id: Any, annotations: list[dict[str, Any]]) -> tuple[str, list[dict[str, Any]]]:
    """Daftar sorotan lengkap dibuat langsung dari data laporan (tanpa AI), dengan kutipan [H#] yang bisa ditautkan."""
    groups: dict[str, list[dict[str, Any]]] = {c: [] for c in _ORDER}
    for a in annotations:
        color = str(a.get("color") or "").upper()
        if color in groups and a.get("text_snippet"):
            groups[color].append(a)
    total = sum(len(v) for v in groups.values())
    if total == 0:
        return f'Naskah "{doc_title}" belum memiliki bagian yang disorot.\n\n{_LEGEND}', []
    counts = ", ".join(f"{len(groups[c])} {_TITLES[c].split(':')[0].lower()}" for c in _ORDER if groups[c])
    lines = [f'Bagian yang disorot pada "{doc_title}": {total} kalimat ({counts}).', "", _LEGEND]
    citations: list[dict[str, Any]] = []
    for color in _ORDER:
        items = sorted(groups[color], key=_priority, reverse=True)
        if not items:
            continue
        shown = items[: _PER_COLOR[color]]
        lines += ["", f"{_TITLES[color]} ({len(items)})"]
        for a in shown:
            key = f"H{len(citations) + 1}"
            detail = _clip(a.get("reason") or a.get("ai_reason") or "", 110)
            source = _clip(a.get("source_title") or "", 70)
            sim = _priority(a)
            meta = " | ".join(p for p in (f"sumber: {source}" if source and color in ("RED", "ORANGE") else "", f"kemiripan {round(sim * 100 if sim <= 1 else sim)}%" if sim and color in ("RED", "ORANGE") else "", detail) if p)
            lines.append(f'- [{key}] "{_clip(a.get("text_snippet"), 180)}"' + (f" ({meta})" if meta else ""))
            citations.append({
                "key": key, "document_id": None, "document_title": doc_title,
                "report_id": str(report_id) if report_id else None,
                "sentence_id": str(a["sentence_id"]) if a.get("sentence_id") else None,
                "excerpt": _clip(a.get("text_snippet"), 200),
            })
        if len(items) > len(shown):
            lines.append(f"  ... dan {len(items) - len(shown)} kalimat lain pada warna ini. Semuanya ada di ruang kerja hasil.")
    lines += ["", "Klik penanda seperti [H1] untuk membuka kalimat itu di ruang kerja. Tanyakan nomor tertentu bila ingin penjelasan atau saran perbaikannya."]
    return "\n".join(lines), citations
