from __future__ import annotations

import html
from typing import Any

from reportlab.platypus import Paragraph, Spacer


def build_coverage_notes(options: dict[str, Any], body_style: Any, sec_title: Any) -> list[Any]:
    """Catatan cakupan pemeriksaan dan jumlah kalimat yang direvisi pengguna pada sertifikat."""
    lines: list[str] = []
    note = options.get("coverage_note")
    if note:
        lines.append(html.escape(str(note)))
    edited = int(options.get("edited_sentences") or 0)
    if edited > 0:
        local_only = int(options.get("edited_unverified") or 0)
        text = f"{edited} kalimat diganti pengguna melalui fitur Pakai parafrase dan diperiksa ulang terhadap sumber pembanding."
        if local_only:
            text += f" {local_only} di antaranya hanya diperiksa terhadap pembanding internal karena pemindaian web tidak tersedia."
        lines.append(text)
    if not lines:
        return []
    story: list[Any] = [Paragraph("<b>CATATAN HASIL</b>", sec_title), Spacer(1, 3)]
    story.extend(Paragraph(text, body_style) for text in lines)
    story.append(Spacer(1, 10))
    return story
