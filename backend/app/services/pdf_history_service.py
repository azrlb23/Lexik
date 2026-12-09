from __future__ import annotations

import html
import io
from datetime import datetime, timezone
from typing import Any

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from app.services.pdf_brand_backdrop import FONT_BOLD, FONT_REG, LexikMarkFlowable, draw_certificate_backdrop
from app.services.pdf_certificate_service import _format_wib
from app.services.pdf_certificate_template import BORDER_HAIRLINE, TEXT_MAIN, TEXT_MUTED, TEXT_SLATE

_MODE_LABELS = {"FULL": "Audit Penuh", "TIER1_ONLY": "Pindai Cepat", "QUICK": "Pindai Cepat", "FAST": "Pindai Cepat"}
_STATUS_LABELS = {
    "COMPLETED": "Selesai", "SUCCESS": "Selesai",
    "QUEUED": "Diproses", "PROCESSING": "Diproses", "PENDING": "Diproses",
    "FAILED": "Gagal", "CANCELLED": "Dibatalkan", "REVOKED": "Dibatalkan", "CANCEL": "Dibatalkan",
}


def _fmt_mode(val: Any) -> str:
    key = str(val or "").upper()
    return _MODE_LABELS.get(key, str(val or "-"))


def _fmt_status(val: Any) -> str:
    key = str(val or "").upper()
    return _STATUS_LABELS.get(key, str(val or "-"))


def _fmt_score(val: Any) -> str:
    if val is None or val == "":
        return "-"
    try:
        return f"{float(val):.1f}%"
    except (TypeError, ValueError):
        return "-"


def _build_header(total_rows: int, base: ParagraphStyle) -> Table:
    brand = ParagraphStyle("HisBrand", parent=base, fontName=FONT_BOLD, fontSize=15, leading=18, textColor=TEXT_MAIN)
    title_r = ParagraphStyle("HisTitle", parent=base, fontName=FONT_BOLD, fontSize=16, leading=20, alignment=2, textColor=TEXT_MAIN)
    sub_r = ParagraphStyle("HisSub", parent=base, fontName=FONT_REG, fontSize=8, leading=11, alignment=2, textColor=TEXT_MUTED)
    left = Table([[LexikMarkFlowable(22), Paragraph("lexik", brand)]], colWidths=[30, 270], style=TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("LEFTPADDING", (0, 0), (-1, -1), 0),
        ("RIGHTPADDING", (0, 0), (-1, -1), 0), ("TOPPADDING", (0, 0), (-1, -1), 0), ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
    ]))
    right = [Paragraph("RIWAYAT PEMERIKSAAN", title_r), Spacer(1, 2), Paragraph(f"Total: {total_rows} naskah", sub_r)]
    tbl = Table([[left, right]], colWidths=[300, 222])
    tbl.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (-1, -1), 0),
        ("RIGHTPADDING", (0, 0), (-1, -1), 0), ("BOTTOMPADDING", (0, 0), (-1, -1), 12),
    ]))
    return tbl


def _build_meta(user_name: str, user_email: str, date_str: str, base: ParagraphStyle) -> Table:
    cap = ParagraphStyle("HisCap", parent=base, fontName=FONT_BOLD, fontSize=7.5, leading=10, textColor=TEXT_MUTED)
    val_b = ParagraphStyle("HisValB", parent=base, fontName=FONT_BOLD, fontSize=9.5, leading=13, textColor=TEXT_MAIN)
    val_s = ParagraphStyle("HisValS", parent=base, fontName=FONT_REG, fontSize=8.5, leading=12.5, textColor=TEXT_SLATE)
    left = [Paragraph("PEMILIK AKUN", cap), Spacer(1, 2), Paragraph(html.escape(user_name or "Pengguna"), val_b), Paragraph(html.escape(user_email or "-"), val_s)]
    right = [Paragraph("TANGGAL UNDUH", cap), Spacer(1, 2), Paragraph(html.escape(date_str), val_s)]
    tbl = Table([[left, right]], colWidths=[312, 210])
    tbl.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (-1, -1), 0),
        ("RIGHTPADDING", (0, 0), (-1, -1), 0), ("TOPPADDING", (0, 0), (-1, -1), 4), ("BOTTOMPADDING", (0, 0), (-1, -1), 12),
    ]))
    return tbl


def _build_history_table(rows: list[dict[str, Any]], base: ParagraphStyle) -> Table:
    th = ParagraphStyle("HisTh", parent=base, fontName=FONT_BOLD, fontSize=7.5, leading=10, textColor=TEXT_MUTED)
    cell = ParagraphStyle("HisCell", parent=base, fontName=FONT_REG, fontSize=8, leading=11.5, textColor=TEXT_SLATE)
    cell_b = ParagraphStyle("HisCellB", parent=base, fontName=FONT_BOLD, fontSize=8, leading=11.5, textColor=TEXT_MAIN)
    headers = ["NO", "NAMA NASKAH", "MODE", "STATUS", "KEMIRIPAN", "TANGGAL"]
    table_rows: list[list[Any]] = [[Paragraph(h, th) for h in headers]]
    extra_style: list[tuple[Any, ...]] = []
    if rows:
        for idx, item in enumerate(rows, 1):
            fname = html.escape(str(item.get("filename") or item.get("original_filename") or item.get("document_title") or "-"))
            v_url = str(item.get("verify_url") or "").strip()
            if v_url.startswith(("https://", "http://")):
                name_para = Paragraph(f'<link href="{html.escape(v_url, quote=True)}" color="#0F766E"><u>{fname}</u></link>', cell_b)
            else:
                name_para = Paragraph(fname, cell_b)
            dt_val = item.get("created_at") or item.get("started_at") or item.get("date")
            dt_str = html.escape(_format_wib(dt_val) if dt_val else "-")
            table_rows.append([
                Paragraph(f"{idx}.", cell),
                name_para,
                Paragraph(html.escape(_fmt_mode(item.get("audit_depth") or item.get("mode"))), cell),
                Paragraph(html.escape(_fmt_status(item.get("status"))), cell),
                Paragraph(html.escape(_fmt_score(item.get("score_composite") if "score_composite" in item else item.get("score"))), cell_b),
                Paragraph(dt_str, cell),
            ])
    else:
        table_rows.append([Paragraph("Belum ada riwayat pemeriksaan naskah.", cell), "", "", "", "", ""])
        extra_style.append(("SPAN", (0, 1), (-1, 1)))
    tbl = Table(table_rows, colWidths=[28, 198, 72, 74, 62, 88], repeatRows=1)
    tbl.setStyle(TableStyle([
        ("LINEBELOW", (0, 0), (-1, 0), 0.8, TEXT_MAIN),
        ("LINEBELOW", (0, 1), (-1, -1), 0.5, BORDER_HAIRLINE),
        ("TOPPADDING", (0, 0), (-1, -1), 6), ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ("LEFTPADDING", (0, 0), (-1, -1), 4), ("RIGHTPADDING", (0, 0), (-1, -1), 4),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"), *extra_style,
    ]))
    return tbl


def generate_history_pdf(
    user_name: str, user_email: str, rows: list[dict[str, Any]], generated_at: Any | None = None,
) -> bytes:
    """Membuat berkas PDF riwayat pemeriksaan naskah bermerek Lexik."""
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, rightMargin=36, leftMargin=36, topMargin=36, bottomMargin=36)
    base = getSampleStyleSheet()["Normal"]
    date_str = _format_wib(generated_at or datetime.now(timezone.utc))
    foot_style = ParagraphStyle("HisFoot", parent=base, fontName=FONT_REG, fontSize=7, leading=9.5, textColor=colors.HexColor("#94A3B8"), alignment=1)
    story = [
        _build_header(len(rows), base),
        _build_meta(user_name, user_email, date_str, base),
        _build_history_table(rows, base),
        Spacer(1, 16),
        Paragraph("Laporan riwayat pemeriksaan ini diterbitkan otomatis oleh Lexik. Klik nama naskah untuk membuka halaman verifikasi.", foot_style),
    ]
    doc.build(story, onFirstPage=draw_certificate_backdrop, onLaterPages=draw_certificate_backdrop)
    return buf.getvalue()
