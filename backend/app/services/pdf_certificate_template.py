from __future__ import annotations

import html
from typing import Any

from reportlab.lib import colors
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.platypus import Paragraph, Spacer, Table, TableStyle

from app.services.pdf_brand_backdrop import FONT_BOLD, FONT_REG

TEXT_MAIN = colors.HexColor("#101820")
TEXT_SLATE = colors.HexColor("#354B60")
TEXT_MUTED = colors.HexColor("#64748B")
BORDER_HAIRLINE = colors.HexColor("#E5E7EB")


def get_certificate_styles() -> dict[str, Any]:
    styles = getSampleStyleSheet()
    base = styles["Normal"]
    return {
        "styles": styles,
        "brand_style": ParagraphStyle("Brand", parent=base, fontName=FONT_BOLD, fontSize=15, leading=18, textColor=TEXT_MAIN),
        "brand_sub": ParagraphStyle("BrandSub", parent=base, fontName=FONT_REG, fontSize=7, leading=10, textColor=TEXT_MUTED),
        "badge_style": ParagraphStyle("Badge", parent=base, fontName=FONT_BOLD, fontSize=8, leading=11, textColor=TEXT_SLATE),
        "title_style": ParagraphStyle("Title", parent=base, fontName=FONT_BOLD, fontSize=11, leading=15, textColor=TEXT_MAIN),
        "body_style": ParagraphStyle("Body", parent=base, fontName=FONT_REG, fontSize=8.5, leading=12.5, textColor=TEXT_SLATE),
        "body_bold": ParagraphStyle("BodyBold", parent=base, fontName=FONT_BOLD, fontSize=8.5, leading=12.5, textColor=TEXT_MAIN),
        "score_num_comp": ParagraphStyle("ScoreComp", parent=base, fontName=FONT_BOLD, fontSize=24, leading=28, textColor=TEXT_MAIN),
        "score_num_lex": ParagraphStyle("ScoreLex", parent=base, fontName=FONT_BOLD, fontSize=15, leading=19, textColor=TEXT_MAIN),
        "score_num_sem": ParagraphStyle("ScoreSem", parent=base, fontName=FONT_BOLD, fontSize=15, leading=19, textColor=TEXT_MAIN),
        "score_num_sty": ParagraphStyle("ScoreSty", parent=base, fontName=FONT_BOLD, fontSize=15, leading=19, textColor=TEXT_MAIN),
        "score_sub": ParagraphStyle("ScoreSub", parent=base, fontName=FONT_REG, fontSize=7, leading=10, textColor=TEXT_MUTED),
        "sec_title": ParagraphStyle("SecTitle", parent=base, fontName=FONT_BOLD, fontSize=8, leading=11, textColor=TEXT_MUTED),
    }


def build_scores_table(
    score_comp: float, score_lex: float, score_sem: float, score_sty: float, s: dict[str, Any]
) -> Table:
    sub = s["score_sub"]
    cards = [
        ("SKOR KOMPOSIT", score_comp, s["score_num_comp"], "Indeks gabungan"),
        ("LEKSIKAL", score_lex, s["score_num_lex"], "Kecocokan langsung"),
        ("SEMANTIK", score_sem, s["score_num_sem"], "Kesamaan makna"),
        ("POLA AI", score_sty, s["score_num_sty"], "Gaya penulisan"),
    ]
    row = [
        [Paragraph(f"<b>{lbl}</b>", sub), Spacer(1, 2), Paragraph(f"{val:.1f}%", num_style), Spacer(1, 1), Paragraph(desc, sub)]
        for lbl, val, num_style, desc in cards
    ]
    table = Table([row], colWidths=[148, 124, 124, 126])
    table.setStyle(TableStyle([
        ("TOPPADDING", (0, 0), (-1, -1), 8),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
        ("LEFTPADDING", (0, 0), (-1, -1), 0),
        ("RIGHTPADDING", (0, 0), (-1, -1), 4),
        ("VALIGN", (0, 0), (-1, -1), "BOTTOM"),
    ]))
    return table


def build_matched_sources_table(
    matched_sources: list[dict[str, Any]] | None, body_style: Any, body_bold: Any
) -> Table:
    cell_reg = body_style or ParagraphStyle("CellReg", fontName="Helvetica", fontSize=8.5, leading=12, textColor=TEXT_SLATE)
    cell_bld = body_bold or ParagraphStyle("CellBld", fontName="Helvetica-Bold", fontSize=8.5, leading=12, textColor=TEXT_MAIN)
    th_style = ParagraphStyle("ThHdr", parent=cell_bld, fontSize=7.5, textColor=TEXT_MUTED)

    if matched_sources:
        headers = ["NO", "DOKUMEN / SUMBER RUJUKAN", "KEMIRIPAN", "KATEGORI"]
        table_rows = [[Paragraph(h, th_style) for h in headers]]
        for idx, src in enumerate(matched_sources[:4], 1):
            raw_title = src.get("source_title") or src.get("title") or "Dokumen Korpus Terindeks"
            src_title = html.escape(str(raw_title))
            if "contribution_pct" in src and src.get("contribution_pct") is not None:
                sim_str = f"{float(src['contribution_pct']):.1f}%"
            else:
                sim_pct = float(src.get("similarity", 0) or 0)
                sim_str = f"{sim_pct * 100:.1f}%" if sim_pct <= 1.0 else f"{sim_pct:.1f}%"
            tier = src.get("tier", "T1")
            tier_label = "Leksikal" if tier == "T1" else ("Semantik" if tier == "T2" else "Pola AI")
            table_rows.append([
                Paragraph(f"{idx}.", cell_reg),
                Paragraph(src_title, cell_bld),
                Paragraph(sim_str, cell_bld),
                Paragraph(tier_label, cell_reg),
            ])

        table = Table(table_rows, colWidths=[28, 314, 90, 90], repeatRows=1)
        table.setStyle(TableStyle([
            ("LINEBELOW", (0, 0), (-1, 0), 0.8, TEXT_MAIN),
            ("LINEBELOW", (0, 1), (-1, -1), 0.5, BORDER_HAIRLINE),
            ("TOPPADDING", (0, 0), (-1, -1), 6),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
            ("LEFTPADDING", (0, 0), (-1, -1), 4),
            ("RIGHTPADDING", (0, 0), (-1, -1), 4),
            ("RIGHTPADDING", (1, 0), (1, -1), 16),
            ("LEFTPADDING", (2, 0), (2, -1), 10),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ]))
        return table

    return Table(
        [[Paragraph("Tidak terdeteksi kecocokan signifikan dengan basis korpus pembanding (Naskah Orisinal).", cell_reg)]],
        colWidths=[522],
        style=TableStyle([
            ("LINEABOVE", (0, 0), (-1, 0), 0.5, BORDER_HAIRLINE),
            ("LINEBELOW", (0, 0), (-1, -1), 0.5, BORDER_HAIRLINE),
            ("TOPPADDING", (0, 0), (-1, -1), 10),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 10),
        ]),
    )


def _short_pdf_text(text: str | None, limit: int = 0) -> str:
    del limit
    cleaned = " ".join(str(text or "").split())
    return cleaned if cleaned else "-"


def build_source_quotes_table(heatmap_annotations: list[dict[str, Any]] | None, body_style: Any, body_bold: Any) -> Table | None:
    findings = [a for a in (heatmap_annotations or []) if a.get("tier") in ("T1", "T2") and a.get("color") != "RESOLVED_GREEN"]
    if not findings:
        return None
    findings.sort(key=lambda x: float(x.get("similarity", 0) or 0), reverse=True)
    cell_reg = ParagraphStyle("QReg", parent=body_style, fontSize=8.5, leading=12.5, textColor=TEXT_SLATE)
    cell_bld = ParagraphStyle("QBld", parent=body_bold, fontSize=9, leading=13, textColor=TEXT_MAIN, spaceAfter=2)
    rows = []
    for idx, item in enumerate(findings[:5], 1):
        sim = float(item.get("similarity", 0) or 0)
        sim_str = f"{sim * 100:.1f}%" if sim <= 1.0 else f"{sim:.1f}%"
        src_title = html.escape(_short_pdf_text(item.get("source_title") or "Sumber Pembanding"))
        quote = item.get("matched_source_text") or "Kecocokan berbasis judul atau cuplikan indeks."
        snippet = html.escape(_short_pdf_text(item.get("text_snippet")))
        quote_text = html.escape(_short_pdf_text(quote))
        block = [
            Paragraph(f"<b>{src_title}</b> &nbsp;—&nbsp; <font color='#0F172A'><b>Skor: {sim_str}</b></font>", cell_bld),
            Paragraph(f"<b>Kalimat Naskah:</b> {snippet}", cell_reg),
            Paragraph(f"<b>Kutipan Sumber:</b> {quote_text}", cell_reg),
        ]
        rows.append([Paragraph(f"<b>{idx}.</b>", cell_bld), block])
    table = Table(rows, colWidths=[26, 496])
    table.setStyle(TableStyle([
        ("LINEABOVE", (0, 0), (-1, 0), 0.8, TEXT_MAIN), ("LINEBELOW", (0, 0), (-1, -1), 0.5, BORDER_HAIRLINE),
        ("TOPPADDING", (0, 0), (-1, -1), 5), ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ("LEFTPADDING", (0, 0), (-1, -1), 4), ("RIGHTPADDING", (0, 0), (-1, -1), 4), ("VALIGN", (0, 0), (-1, -1), "TOP"),
    ]))
    return table
