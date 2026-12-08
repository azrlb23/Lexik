from __future__ import annotations

import io
from typing import Any

import qrcode
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.utils import ImageReader
from reportlab.platypus import Paragraph, Spacer, Table, TableStyle

TEXT_MAIN = colors.HexColor("#101820")
TEXT_SLATE = colors.HexColor("#354B60")
TEXT_MUTED = colors.HexColor("#64748B")


def build_header_table(
    created_at_str: str, brand_style: Any, brand_sub: Any, styles: Any,
) -> Table:
    big_inv = ParagraphStyle("InvBig", parent=styles["Normal"], fontName="Helvetica-Bold", fontSize=24, leading=28, textColor=TEXT_MAIN)
    date_sub = ParagraphStyle("InvDate", parent=styles["Normal"], fontName="Helvetica", fontSize=8.5, leading=12, textColor=TEXT_SLATE)
    left = [Paragraph("INVOICE", big_inv), Spacer(1, 2), Paragraph(created_at_str, date_sub)]

    mark = Table([[""]], colWidths=[18], rowHeights=[18], style=TableStyle([("BACKGROUND", (0, 0), (-1, -1), TEXT_MAIN)]))
    brand_block = [Paragraph("VeriText AI", brand_style), Paragraph("Sistem Audit Orisinalitas", brand_sub)]
    right_inner = Table([[mark, brand_block]], colWidths=[24, 146], style=TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 0),
        ("RIGHTPADDING", (0, 0), (-1, -1), 0),
        ("TOPPADDING", (0, 0), (-1, -1), 0),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
    ]))
    header_table = Table([[left, right_inner]], colWidths=[352, 170])
    header_table.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 0),
        ("RIGHTPADDING", (0, 0), (-1, -1), 0),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 14),
    ]))
    return header_table


def build_meta_table(
    safe_user_name: str, safe_user_email: str,
    safe_order_id: str, paid_at_str: str,
    status_display: str, status_color: str,
    section_title: Any, body_style: Any,
) -> Table:
    cap = ParagraphStyle("InvCap", parent=section_title, fontSize=8, leading=11, textColor=TEXT_MUTED)
    val_b = ParagraphStyle("InvValB", parent=body_style, fontName="Helvetica-Bold", fontSize=9.5, leading=13, textColor=TEXT_MAIN)
    val_s = ParagraphStyle("InvValS", parent=body_style, fontSize=8.5, leading=12.5, textColor=TEXT_SLATE)

    buyer_info = [
        Paragraph("Ditagihkan kepada :", cap),
        Spacer(1, 3),
        Paragraph(safe_user_name, val_b),
        Paragraph(safe_user_email, val_s),
        Paragraph(f"Order ID: {safe_order_id}", val_s),
    ]
    tx_info = [
        Paragraph("Detail Tagihan :", cap),
        Spacer(1, 3),
        Paragraph(f"<font color='{status_color}'><b>{status_display}</b></font>", val_b),
        Paragraph(f"Pelunasan: {paid_at_str}", val_s),
        Paragraph("VeriText AI · Indonesia", val_s),
    ]
    meta_table = Table([[buyer_info, tx_info]], colWidths=[312, 210])
    meta_table.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 0),
        ("RIGHTPADDING", (0, 0), (-1, -1), 0),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 10),
    ]))
    return meta_table


def draw_invoice_footer(
    verify_url: str, safe_payment_method: str, safe_midtrans_id: str,
):
    qr = qrcode.QRCode(version=1, box_size=3, border=1)
    qr.add_data(verify_url)
    qr.make(fit=True)
    qr_buf = io.BytesIO()
    qr.make_image(fill_color="#101820", back_color="white").save(qr_buf, format="PNG")
    qr_buf.seek(0)
    qr_img = ImageReader(qr_buf)

    def _draw(canvas: Any, _doc: Any) -> None:
        canvas.saveState()
        page_w, _ = A4
        band_h = 112
        canvas.setFillColor(TEXT_MAIN)
        canvas.rect(0, 0, page_w, band_h, stroke=0, fill=1)

        canvas.setFillColor(colors.white)
        canvas.setFont("Helvetica-Bold", 8.5)
        canvas.drawString(42, band_h - 30, "Syarat & Ketentuan")
        canvas.setFillColor(colors.HexColor("#CBD5E1"))
        canvas.setFont("Helvetica", 7.5)
        canvas.drawString(42, band_h - 46, "Token berlaku permanen untuk seluruh layanan")
        canvas.drawString(42, band_h - 58, "audit orisinalitas dan parafrase AI VeriText.")
        canvas.drawString(42, band_h - 70, "Naskah pengguna tidak disimpan ke korpus.")

        canvas.setFillColor(colors.white)
        canvas.setFont("Helvetica-Bold", 8.5)
        canvas.drawString(290, band_h - 30, "Metode Pembayaran")
        canvas.setFillColor(colors.HexColor("#CBD5E1"))
        canvas.setFont("Helvetica", 7.5)
        canvas.drawString(290, band_h - 46, safe_payment_method[:32])
        canvas.drawString(290, band_h - 58, f"Tx ID: {safe_midtrans_id[:28]}")
        canvas.drawString(290, band_h - 70, "Pindai QR untuk verifikasi resmi")

        qr_size = 64
        qr_x = page_w - 42 - qr_size
        qr_y = (band_h - qr_size) / 2
        canvas.setFillColor(colors.white)
        canvas.rect(qr_x - 3, qr_y - 3, qr_size + 6, qr_size + 6, stroke=0, fill=1)
        canvas.drawImage(qr_img, qr_x, qr_y, width=qr_size, height=qr_size)
        canvas.restoreState()

    return _draw
