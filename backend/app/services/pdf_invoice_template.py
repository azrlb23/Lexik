from __future__ import annotations

import contextlib
import datetime
from typing import Any

from reportlab.lib import colors
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.platypus import Paragraph, Table, TableStyle

from app.services.pdf_brand_backdrop import FONT_BOLD, FONT_REG

TEXT_MAIN = colors.HexColor("#101820")
TEXT_SLATE = colors.HexColor("#354B60")
TEXT_MUTED = colors.HexColor("#64748B")
BORDER_HAIRLINE = colors.HexColor("#CBD5E1")


def format_dt(dt_val: Any) -> str:
    if isinstance(dt_val, (datetime.datetime, datetime.date)):
        return dt_val.strftime("%d %B %Y, %H:%M WIB")
    if isinstance(dt_val, str) and dt_val:
        with contextlib.suppress(Exception):
            parsed = datetime.datetime.fromisoformat(dt_val)
            return parsed.strftime("%d %B %Y, %H:%M WIB")
        return str(dt_val)
    return "-"


def get_invoice_styles() -> dict[str, ParagraphStyle]:
    styles = getSampleStyleSheet()
    return {
        "styles": styles,
        "brand_style": ParagraphStyle("InvBrand", parent=styles["Normal"], fontName=FONT_BOLD, fontSize=12, leading=15, textColor=TEXT_MAIN),
        "brand_sub": ParagraphStyle("InvBrandSub", parent=styles["Normal"], fontName=FONT_REG, fontSize=7, leading=10, textColor=TEXT_MUTED),
        "section_title": ParagraphStyle("InvSecTitle", parent=styles["Normal"], fontName=FONT_BOLD, fontSize=8.5, leading=12, textColor=TEXT_MUTED),
        "body_style": ParagraphStyle("InvBody", parent=styles["Normal"], fontName=FONT_REG, fontSize=8.5, leading=12, textColor=TEXT_SLATE),
        "body_bold": ParagraphStyle("InvBodyBold", parent=styles["Normal"], fontName=FONT_BOLD, fontSize=8.5, leading=12, textColor=TEXT_MAIN),
    }


def resolve_invoice_status_styling(safe_status: str, styles: Any) -> tuple[str, str]:
    if safe_status == "PAID":
        return "LUNAS / TERBAYAR", "#047857"
    if safe_status == "PENDING":
        return "MENUNGGU PEMBAYARAN", "#354B60"
    if safe_status in ("CANCEL", "EXPIRED"):
        return "DIBATALKAN / KEDALUWARSA", "#64748B"
    return "TRANSAKSI GAGAL", "#B91C1C"


def build_items_table(
    safe_package_name: str, token_amount: int, gross_amount: float, body_style: Any, body_bold: Any
) -> Table:
    formatted_gross = f"Rp {gross_amount:,.0f}".replace(",", ".")
    unit_rate = int(round(gross_amount / max(1, token_amount)))
    formatted_unit = f"Rp {unit_rate:,.0f}".replace(",", ".")
    th = ParagraphStyle("InvTh", parent=body_bold, fontSize=7.5, textColor=TEXT_MAIN)
    th_r = ParagraphStyle("InvThR", parent=th, alignment=2)
    val_r = ParagraphStyle("InvValR", parent=body_style, alignment=2, textColor=TEXT_MAIN)
    val_rb = ParagraphStyle("InvValRB", parent=body_bold, alignment=2, textColor=TEXT_MAIN)

    items_data = [
        [Paragraph("DESKRIPSI ITEM", th), Paragraph("HARGA SATUAN", th_r), Paragraph("JUMLAH", th_r), Paragraph("TOTAL", th_r)],
        [
            Paragraph(
                f"<b>{safe_package_name}</b><br/><font size='7.5' color='#64748B'>Kuota token audit orisinalitas &amp; parafrase AI Lexik.</font>",
                body_style,
            ),
            Paragraph(formatted_unit, val_r),
            Paragraph(f"{token_amount} Token", val_r),
            Paragraph(formatted_gross, val_rb),
        ],
        ["", "", Paragraph("SUBTOTAL", val_rb), Paragraph(formatted_gross, val_rb)],
        ["", "", Paragraph("Biaya Layanan", val_r), Paragraph("Rp 0", val_r)],
        ["", "", Paragraph("TOTAL TAGIHAN", val_rb), Paragraph(f"<b>{formatted_gross}</b>", val_rb)],
    ]

    table = Table(items_data, colWidths=[252, 95, 80, 95])
    table.setStyle(TableStyle([
        ("LINEABOVE", (0, 0), (-1, 0), 0.9, TEXT_MAIN),
        ("LINEBELOW", (0, 0), (-1, 0), 0.9, TEXT_MAIN),
        ("LINEBELOW", (0, 1), (-1, 1), 0.9, TEXT_MAIN),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, 0), 8),
        ("BOTTOMPADDING", (0, 0), (-1, 0), 8),
        ("TOPPADDING", (0, 1), (-1, 1), 14),
        ("BOTTOMPADDING", (0, 1), (-1, 1), 14),
        ("TOPPADDING", (0, 2), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 2), (-1, -1), 5),
        ("LEFTPADDING", (0, 0), (-1, -1), 0),
        ("RIGHTPADDING", (0, 0), (-1, -1), 0),
    ]))
    return table
