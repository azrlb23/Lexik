from __future__ import annotations

import io
from typing import Any

import qrcode
from reportlab.lib import colors
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import Image, Paragraph, Spacer, Table, TableStyle

from app.engine.scoring_policy import evaluate_verdict
from app.services.pdf_brand_backdrop import FONT_BOLD, FONT_REG, LexikMarkFlowable

TEXT_MAIN = colors.HexColor("#101820")
TEXT_SLATE = colors.HexColor("#354B60")
TEXT_MUTED = colors.HexColor("#64748B")


def build_certificate_header_table(
    verification_uuid: str, brand_style: Any, brand_sub: Any, badge_style: Any, styles: Any
) -> list[Any]:
    brand_text = [Paragraph("lexik", brand_style)]
    left_header = Table([[LexikMarkFlowable(22), brand_text]], colWidths=[30, 294], style=TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), 0),
        ("RIGHTPADDING", (0, 0), (-1, -1), 0),
        ("TOPPADDING", (0, 0), (-1, -1), 0),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
    ]))
    title_right = ParagraphStyle("CertBig", parent=styles["Normal"], fontName=FONT_BOLD, fontSize=20, leading=23, alignment=2, textColor=TEXT_MAIN)
    ref_right = ParagraphStyle("CertRef", parent=styles["Normal"], fontName=FONT_REG, fontSize=7.5, leading=10, alignment=2, textColor=TEXT_MUTED)
    right_header = [
        Paragraph("SERTIFIKAT", title_right),
        Spacer(1, 2),
        Paragraph(f"REF. {str(verification_uuid)[:18].upper()}", ref_right),
    ]
    header_table = Table([[left_header, right_header]], colWidths=[332, 190])
    header_table.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 0),
        ("RIGHTPADDING", (0, 0), (-1, -1), 0),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 14),
    ]))
    return [header_table]


def certificate_verdict(
    score: float,
    matched_sources: list[dict[str, Any]] | None = None,
    heatmap_annotations: list[dict[str, Any]] | None = None,
) -> tuple[str, str]:
    """Label dan warna status resmi berdasarkan skor kemiripan komposit."""
    return evaluate_verdict(score, matched_sources=matched_sources, heatmap_annotations=heatmap_annotations)


def build_certificate_meta_table(
    safe_doc_title: str, report_id: str, safe_user_name: str,
    date_str: str, body_style: Any, body_bold: Any, score_composite: float = 0.0,
    matched_sources: list[dict[str, Any]] | None = None,
    heatmap_annotations: list[dict[str, Any]] | None = None,
) -> Table:
    verdict, tone = certificate_verdict(score_composite, matched_sources=matched_sources, heatmap_annotations=heatmap_annotations)
    cap = ParagraphStyle("MetaCap", parent=body_bold, fontName=FONT_BOLD, fontSize=7.5, leading=10, textColor=TEXT_MUTED)
    val_b = ParagraphStyle("MetaValB", parent=body_bold, fontName=FONT_BOLD, fontSize=9.5, leading=13, textColor=TEXT_MAIN)
    val_s = ParagraphStyle("MetaValS", parent=body_style, fontName=FONT_REG, fontSize=8.5, leading=12.5, textColor=TEXT_SLATE)

    left_col = [
        Paragraph("NASKAH DIAUDIT", cap),
        Spacer(1, 3),
        Paragraph(safe_doc_title, val_b),
        Spacer(1, 2),
        Paragraph(f"Penulis: {safe_user_name}", val_s),
        Paragraph(f"ID Laporan: {str(report_id)[:18]}", val_s),
    ]
    right_col = [
        Paragraph("STATUS EVALUASI", cap),
        Spacer(1, 3),
        Paragraph(f"<font color='{tone}'><b>{verdict}</b></font>", val_b),
        Spacer(1, 2),
        Paragraph(f"Tanggal Audit: {date_str}", val_s),
        Paragraph("Mesin: Lexik Audit Engine", val_s),
    ]
    meta_table = Table([[left_col, right_col]], colWidths=[276, 246])
    meta_table.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ("LEFTPADDING", (0, 0), (-1, -1), 0),
        ("RIGHTPADDING", (0, 0), (-1, -1), 0),
    ]))
    return meta_table


def build_certificate_qr_table(
    verify_url: str, verification_uuid: str, body_style: Any, body_bold: Any, styles: Any
) -> Table:
    qr = qrcode.QRCode(version=1, box_size=4, border=1)
    qr.add_data(verify_url)
    qr.make(fit=True)
    qr_buf = io.BytesIO()
    qr.make_image(fill_color="#101820", back_color="white").save(qr_buf, format="PNG")
    qr_buf.seek(0)
    qr_flowable = Image(qr_buf, width=96, height=96)

    qr_head = ParagraphStyle("QrHead", parent=styles["Normal"], fontName=FONT_BOLD, fontSize=8.5, leading=12, textColor=TEXT_MAIN)
    qr_note = ParagraphStyle("QrNote", parent=styles["Normal"], fontName=FONT_REG, fontSize=8, leading=11.5, textColor=TEXT_SLATE)
    qr_url = ParagraphStyle("QrUrl", parent=body_bold, fontName=FONT_BOLD, fontSize=8, leading=11.5, textColor=TEXT_MAIN)
    qr_text = [
        Paragraph("VERIFIKASI KEASLIAN DIGITAL", qr_head),
        Spacer(1, 3),
        Paragraph("Sertifikat ini diterbitkan otomatis oleh Lexik dan sah tanpa tanda tangan basah. Pindai kode QR di samping atau buka tautan berikut:", qr_note),
        Spacer(1, 4),
        Paragraph(f"<u>{verify_url}</u>", qr_url),
        Spacer(1, 3),
        Paragraph(f"No. Ref: {verification_uuid}", ParagraphStyle("QrUid", parent=qr_note, fontSize=7.5, textColor=TEXT_MUTED)),
    ]

    qr_table = Table([["", qr_flowable, qr_text]], colWidths=[18, 112, 392])
    qr_table.setStyle(TableStyle([
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ("LEFTPADDING", (0, 0), (-1, -1), 0),
        ("RIGHTPADDING", (0, 0), (-1, -1), 0),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
    ]))
    return qr_table
