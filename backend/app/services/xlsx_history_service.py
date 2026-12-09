from __future__ import annotations

import io
from datetime import datetime, timezone
from typing import Any

import openpyxl
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side

from app.core.security import sanitize_csv_formula
from app.services.pdf_certificate_service import _format_wib
from app.services.pdf_history_service import _fmt_mode, _fmt_score, _fmt_status

_INK = "101820"
_SLATE = "354B60"
_MUTED = "64748B"
_LINK = "0F766E"
_OK = "047857"
_ERR = "B91C1C"
_HDR_BG = "F4F5F7"
_LINE = "E5E7EB"
_COL_WIDTHS = {"A": 6, "B": 46, "C": 16, "D": 15, "E": 14, "F": 24}


def _status_color(status_label: str) -> str:
    if status_label == "Selesai":
        return _OK
    if status_label in ("Gagal", "Dibatalkan"):
        return _ERR
    return _SLATE


def generate_history_xlsx(
    user_name: str,
    user_email: str,
    rows: list[dict[str, Any]],
    generated_at: Any | None = None,
) -> bytes:
    """Membuat berkas Excel (.xlsx) riwayat pemeriksaan bermerek Lexik."""
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Riwayat Pemeriksaan"
    ws.views.sheetView[0].showGridLines = False
    ws.freeze_panes = "A6"

    date_str = _format_wib(generated_at or datetime.now(timezone.utc))
    safe_name = sanitize_csv_formula(user_name or "Pengguna")
    safe_email = sanitize_csv_formula(user_email or "-")

    ws["A1"] = "lexik"
    ws["A1"].font = Font(name="Calibri", size=18, bold=True, color=_INK)
    ws["A1"].alignment = Alignment(vertical="center")
    ws.merge_cells("B1:F1")
    ws["B1"] = "RIWAYAT PEMERIKSAAN"
    ws["B1"].font = Font(name="Calibri", size=13, bold=True, color=_INK)
    ws["B1"].alignment = Alignment(horizontal="right", vertical="center")
    ws.row_dimensions[1].height = 28

    ws.merge_cells("A2:C2")
    ws["A2"] = f"Pemilik Akun: {safe_name} ({safe_email})"
    ws["A2"].font = Font(name="Calibri", size=9, color=_SLATE)
    ws["A2"].alignment = Alignment(horizontal="left", vertical="center")
    ws.merge_cells("D2:F2")
    ws["D2"] = f"Tanggal Unduh: {date_str}"
    ws["D2"].font = Font(name="Calibri", size=9, color=_SLATE)
    ws["D2"].alignment = Alignment(horizontal="right", vertical="center")

    ws.merge_cells("A3:F3")
    ws["A3"] = f"Total: {len(rows)} naskah — Klik nama naskah untuk membuka halaman verifikasi sertifikat di Lexik."
    ws["A3"].font = Font(name="Calibri", size=8.5, italic=True, color=_MUTED)

    headers = ["NO", "NAMA NASKAH", "MODE", "STATUS", "KEMIRIPAN", "TANGGAL"]
    hdr_fill = PatternFill(fill_type="solid", fgColor=_HDR_BG)
    hdr_font = Font(name="Calibri", size=9.5, bold=True, color=_INK)
    hdr_border = Border(bottom=Side(style="medium", color=_INK))
    ws.row_dimensions[5].height = 22
    for col_idx, label in enumerate(headers, 1):
        cell = ws.cell(row=5, column=col_idx, value=label)
        cell.fill = hdr_fill
        cell.font = hdr_font
        cell.border = hdr_border
        cell.alignment = Alignment(horizontal="center" if col_idx in (1, 5) else "left", vertical="center")

    row_border = Border(bottom=Side(style="thin", color=_LINE))
    if rows:
        for idx, item in enumerate(rows, 1):
            r = 5 + idx
            ws.row_dimensions[r].height = 22
            fname = sanitize_csv_formula(str(item.get("filename") or item.get("original_filename") or item.get("document_title") or "-"))
            verify_url = str(item.get("verify_url") or "").strip()
            mode_s = sanitize_csv_formula(_fmt_mode(item.get("audit_depth") or item.get("mode")))
            status_s = sanitize_csv_formula(_fmt_status(item.get("status")))
            score_raw = item.get("score_composite") if "score_composite" in item else item.get("score")
            score_s = sanitize_csv_formula(_fmt_score(score_raw))
            dt_val = item.get("created_at") or item.get("started_at") or item.get("date")
            dt_s = sanitize_csv_formula(_format_wib(dt_val) if dt_val else "-")

            vals = [idx, fname, mode_s, status_s, score_s, dt_s]
            for col_idx, val in enumerate(vals, 1):
                c = ws.cell(row=r, column=col_idx, value=val)
                c.border = row_border
                c.font = Font(name="Calibri", size=10, color=_SLATE)
                c.alignment = Alignment(horizontal="center" if col_idx in (1, 5) else "left", vertical="center")

            name_cell = ws.cell(row=r, column=2)
            if verify_url.startswith(("https://", "http://")):
                name_cell.hyperlink = verify_url
                name_cell.font = Font(name="Calibri", size=10, bold=True, underline="single", color=_LINK)
            else:
                name_cell.font = Font(name="Calibri", size=10, bold=True, color=_INK)

            ws.cell(row=r, column=4).font = Font(name="Calibri", size=10, bold=True, color=_status_color(status_s))
            ws.cell(row=r, column=5).font = Font(name="Calibri", size=10, bold=True, color=_INK)
    else:
        ws.merge_cells("A6:F6")
        ws["A6"] = "Belum ada riwayat pemeriksaan naskah."
        ws["A6"].font = Font(name="Calibri", size=10, italic=True, color=_MUTED)
        ws["A6"].alignment = Alignment(horizontal="center", vertical="center")
        ws.row_dimensions[6].height = 24

    for col_letter, width in _COL_WIDTHS.items():
        ws.column_dimensions[col_letter].width = width

    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()
