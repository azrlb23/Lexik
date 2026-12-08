from __future__ import annotations

import html
import io
import re
from typing import Any
from urllib.parse import quote

from reportlab.lib.pagesizes import A4
from reportlab.platypus import SimpleDocTemplate, Spacer

from app.core.config import settings
from app.services.pdf_invoice_draw import build_header_table, build_meta_table, draw_invoice_footer
from app.services.pdf_invoice_template import (
    build_items_table,
    format_dt,
    get_invoice_styles,
    resolve_invoice_status_styling,
)


def clean_invoice_filename(order_id: str) -> str:
    name = re.sub(r"[^a-zA-Z0-9_\-]", "_", str(order_id))
    name = re.sub(r"_+", "_", name).strip("_")
    return f"Invoice_Lexik_{name or 'INV'}.pdf"


def generate_invoice_pdf(
    invoice_id: str, order_id: str, user_name: str, user_email: str,
    package_name: str, token_amount: int, gross_amount: float, status: str,
    created_at: Any, payment_method: str | None = None,
    paid_at: Any | None = None, midtrans_transaction_id: str | None = None,
    verify_base_url: str | None = None, **kwargs: Any,
) -> bytes:
    base_url = (verify_base_url or settings.FRONTEND_URL).rstrip("/")
    safe_order_id = html.escape(str(order_id or "ORDER-UNKNOWN"))
    safe_user_name = html.escape(str(user_name or "Pengguna VeriText"))
    safe_user_email = html.escape(str(user_email or "-"))
    safe_package_name = html.escape(str(package_name or "Paket Token"))
    safe_status = str(status or "PENDING").upper()
    safe_payment_method = str(payment_method or "Midtrans Snap")
    safe_midtrans_id = str(midtrans_transaction_id or "-")

    created_at_str = format_dt(created_at)
    paid_at_str = format_dt(paid_at) if paid_at else "-"

    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, rightMargin=42, leftMargin=42, topMargin=42, bottomMargin=130)
    styles_dict = get_invoice_styles()
    styles = styles_dict["styles"]
    status_display, status_color = resolve_invoice_status_styling(safe_status, styles)

    story = [
        build_header_table(created_at_str, styles_dict["brand_style"], styles_dict["brand_sub"], styles),
        Spacer(1, 6),
        build_meta_table(
            safe_user_name, safe_user_email, safe_order_id, paid_at_str,
            status_display, status_color, styles_dict["section_title"], styles_dict["body_style"],
        ),
        Spacer(1, 18),
        build_items_table(
            safe_package_name, token_amount, gross_amount,
            styles_dict["body_style"], styles_dict["body_bold"],
        ),
    ]

    verify_url = f"{base_url}/verify?type=invoice&order_id={quote(str(order_id or ''), safe='')}&invoice_id={quote(str(invoice_id or ''), safe='')}"
    footer_drawer = draw_invoice_footer(verify_url, safe_payment_method, safe_midtrans_id)
    doc.build(story, onFirstPage=footer_drawer, onLaterPages=footer_drawer)
    return buffer.getvalue()
