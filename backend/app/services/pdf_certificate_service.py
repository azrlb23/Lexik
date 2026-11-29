from __future__ import annotations

import html
import io
import re
from datetime import timezone
from typing import Any
from zoneinfo import ZoneInfo

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import HRFlowable, Paragraph, SimpleDocTemplate, Spacer

from app.core.config import settings
from app.services.pdf_certificate_draw import (
    build_certificate_header_table,
    build_certificate_meta_table,
    build_certificate_qr_table,
)
from app.services.pdf_certificate_notes import build_coverage_notes
from app.services.pdf_certificate_template import (
    build_matched_sources_table,
    build_scores_table,
    build_source_quotes_table,
    get_certificate_styles,
)
from app.services.pdf_invoice_service import clean_invoice_filename, generate_invoice_pdf

_ID_MONTHS = (
    "", "Januari", "Februari", "Maret", "April", "Mei", "Juni",
    "Juli", "Agustus", "September", "Oktober", "November", "Desember",
)


def _format_wib(dt: Any) -> str:
    if not hasattr(dt, "strftime"):
        return str(dt)
    aware = dt if getattr(dt, "tzinfo", None) is not None else dt.replace(tzinfo=timezone.utc)
    wib = aware.astimezone(ZoneInfo("Asia/Jakarta"))
    return f"{wib.day:02d} {_ID_MONTHS[wib.month]} {wib.year}, {wib:%H:%M} WIB"


def clean_pdf_filename(document_title: str) -> str:
    name = re.sub(r"\.(pdf|docx?|txt)$", "", document_title, flags=re.IGNORECASE)
    name = re.sub(r"[^a-zA-Z0-9_\-]", "_", name)
    name = re.sub(r"_+", "_", name).strip("_")
    return f"Sertifikat_VeriText_{name or 'Naskah'}.pdf"


def generate_pdf_certificate(
    report_id: str, verification_uuid: str, document_title: str,
    user_name: str, generated_at: Any,
    score_composite: float, score_lexical: float, score_semantic: float, score_stylometric: float,
    matched_sources: list[dict[str, Any]] | None = None, verify_base_url: str | None = None,
    **kwargs: Any,
) -> bytes:
    base_url = (verify_base_url or settings.FRONTEND_URL).rstrip("/")
    safe_doc_title = html.escape(str(document_title or "Naskah"))
    safe_user_name = html.escape(str(user_name or "Pengguna VeriText"))

    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, rightMargin=36, leftMargin=36, topMargin=36, bottomMargin=36)
    s = get_certificate_styles()
    styles = s["styles"]

    date_str = _format_wib(generated_at)

    quotes_table = build_source_quotes_table(kwargs.get("heatmap_annotations"), s["body_style"], s["body_bold"])
    quote_section = [
        Spacer(1, 10),
        Paragraph("<b>RINCIAN KUTIPAN SUMBER TERATAS</b>", s["sec_title"]),
        Spacer(1, 3),
        quotes_table,
    ] if quotes_table is not None else []

    story = [
        *build_certificate_header_table(verification_uuid, s["brand_style"], s["brand_sub"], s["badge_style"], styles),
        Paragraph("SERTIFIKAT HASIL AUDIT ORISINALITAS", s["title_style"]),
        Paragraph("Dokumen resmi bukti pengujian orisinalitas naskah yang memeriksa kesamaan kata, kesamaan makna, dan pola tulisan mesin.", s["body_style"]),
        Spacer(1, 8),
        build_certificate_meta_table(safe_doc_title, report_id, safe_user_name, date_str, s["body_style"], s["body_bold"], score_composite),
        Spacer(1, 10),
        build_scores_table(score_composite, score_lexical, score_semantic, score_stylometric, s),
        Spacer(1, 10),
        *build_coverage_notes(kwargs, s["body_style"], s["sec_title"]),
        Paragraph("<b>RUJUKAN KORPUS DOKUMEN YANG COCOK</b>", s["sec_title"]),
        Spacer(1, 3),
        build_matched_sources_table(matched_sources, s["body_style"], s["body_bold"]),
        *quote_section,
        Spacer(1, 10),
        build_certificate_qr_table(f"{base_url}/verify/{verification_uuid}", verification_uuid, s["body_style"], s["body_bold"], styles),
        Spacer(1, 8),
        HRFlowable(width="100%", thickness=1, color=colors.HexColor("#E4DDF0"), spaceAfter=5),
        Paragraph(
            "Sertifikat ini diterbitkan secara otomatis oleh sistem VeriText AI dan menjaga data pribadi pengguna: naskah tidak ditambahkan ke basis pembanding. "
            "Keaslian sertifikat dapat diperiksa melalui portal verifikasi publik. Hak Cipta VeriText AI.",
            ParagraphStyle("Foot", parent=styles["Normal"], fontName="Helvetica", fontSize=7, leading=9.5, textColor=colors.HexColor("#A3A3A3"), alignment=1),
        ),
    ]

    doc.build(story)
    return buffer.getvalue()


generate_certificate_pdf = generate_pdf_certificate


class PDFCertificateService:
    generate_pdf_certificate = staticmethod(generate_pdf_certificate)
    generate_certificate_pdf = staticmethod(generate_pdf_certificate)
    clean_pdf_filename = staticmethod(clean_pdf_filename)


__all__ = [
    "PDFCertificateService",
    "clean_invoice_filename",
    "clean_pdf_filename",
    "generate_certificate_pdf",
    "generate_invoice_pdf",
    "generate_pdf_certificate",
]
