from __future__ import annotations

import io
from typing import Any

import qrcode
from reportlab.lib import colors
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import Image, Paragraph, Spacer, Table, TableStyle

TEXT_MAIN = colors.HexColor("#101820")
TEXT_SLATE = colors.HexColor("#354B60")
TEXT_MUTED = colors.HexColor("#64748B")
BORDER_HAIRLINE = colors.HexColor("#E5E7EB")
BG_SOFT = colors.HexColor("#F5F6F8")


def build_certificate_header_table(
    verification_uuid: str, brand_style: Any, brand_sub: Any, badge_style: Any, styles: Any
) -> list[Any]:
    mark = Table([[""]], colWidths=[16], rowHeights=[16], style=TableStyle([("BACKGROUND", (0, 0), (-1, -1), TEXT_MAIN)]))
    brand_text = [
        Paragraph("VERITEXT AI", brand_style),
        Paragraph("SISTEM AUDIT ORISINALITAS &amp; INTEGRITAS NASKAH", brand_sub),
    ]
    left_header = Table([[mark, brand_text]], colWidths=[24, 300], style=TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 0),
        ("RIGHTPADDING", (0, 0), (-1, -1), 0),
        ("TOPPADDING", (0, 0), (-1, -1), 0),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
    ]))
    title_right = ParagraphStyle("CertBig", parent=styles["Normal"], fontName="Helvetica-Bold", fontSize=20, leading=23, alignment=2, textColor=TEXT_MAIN)
    ref_right = ParagraphStyle("CertRef", parent=styles["Normal"], fontName="Helvetica", fontSize=7.5, leading=10, alignment=2, textColor=TEXT_MUTED)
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
        ("BOTTOMPADDING", (0, 0), (-1, -1), 10),
    ]))
    return [header_table, Spacer(1, 4)]


def certificate_verdict(score: float) -> tuple[str, str]:
    """Label dan warna status resmi berdasarkan skor kemiripan komposit."""
    if score <= 20:
        return "Memenuhi Standar Orisinalitas", "#047857"
    if score <= 40:
        return "Perlu Tinjauan Lanjutan", "#B45309"
    return "Memerlukan Revisi", "#B91C1C"


def build_certificate_meta_table(
    safe_doc_title: str, report_id: str, safe_user_name: str,
    date_str: str, body_style: Any, body_bold: Any, score_composite: float = 0.0
) -> Table:
    verdict, tone = certificate_verdict(score_composite)
    cap = ParagraphStyle("MetaCap", parent=body_bold, fontSize=7.5, leading=10, textColor=TEXT_MUTED)
    val_b = ParagraphStyle("MetaValB", parent=body_bold, fontSize=9.5, leading=13, textColor=TEXT_MAIN)
    val_s = ParagraphStyle("MetaValS", parent=body_style, fontSize=8.5, leading=12.5, textColor=TEXT_SLATE)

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
        Paragraph("Mesin: VeriText AI Engine", val_s),
    ]
    meta_table = Table([[left_col, right_col]], colWidths=[276, 246])
    meta_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), BG_SOFT),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("TOPPADDING", (0, 0), (-1, -1), 12),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 12),
        ("LEFTPADDING", (0, 0), (-1, -1), 14),
        ("RIGHTPADDING", (0, 0), (-1, -1), 14),
    ]))
    return meta_table


def build_certificate_qr_table(
    verify_url: str, verification_uuid: str, body_style: Any, body_bold: Any, styles: Any
) -> Table:
    qr = qrcode.QRCode(version=1, box_size=3, border=1)
    qr.add_data(verify_url)
    qr.make(fit=True)
    qr_buf = io.BytesIO()
    qr.make_image(fill_color="#101820", back_color="white").save(qr_buf, format="PNG")
    qr_buf.seek(0)
    qr_flowable = Image(qr_buf, width=68, height=68)

    qr_head = ParagraphStyle("QrHead", parent=styles["Normal"], fontName="Helvetica-Bold", fontSize=8, leading=11, textColor=TEXT_MAIN)
    qr_note = ParagraphStyle("QrNote", parent=styles["Normal"], fontName="Helvetica", fontSize=7.5, leading=11, textColor=TEXT_SLATE)
    qr_url = ParagraphStyle("QrUrl", parent=body_bold, fontSize=8, leading=11, textColor=TEXT_MAIN)
    qr_text = [
        Paragraph("VERIFIKASI KEASLIAN DIGITAL", qr_head),
        Spacer(1, 2),
        Paragraph("Sertifikat ini diterbitkan otomatis oleh VeriText AI dan sah tanpa tanda tangan basah. Pindai kode QR atau buka tautan berikut untuk memverifikasi keabsahan laporan:", qr_note),
        Spacer(1, 3),
        Paragraph(f"<u>{verify_url}</u>", qr_url),
        Spacer(1, 2),
        Paragraph(f"No. Ref: {verification_uuid}", ParagraphStyle("QrUid", parent=qr_note, fontSize=7, textColor=TEXT_MUTED)),
    ]

    qr_table = Table([[qr_flowable, qr_text]], colWidths=[82, 440])
    qr_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), BG_SOFT),
        ("TOPPADDING", (0, 0), (-1, -1), 10),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 10),
        ("LEFTPADDING", (0, 0), (-1, -1), 12),
        ("RIGHTPADDING", (0, 0), (-1, -1), 12),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
    ]))
    return qr_table
