"""Pembangun fixture sulit: DOCX judul tebal tanpa gaya, PDF tabel tanpa garis, teks polos."""
from __future__ import annotations

from itertools import groupby

import docx
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table

from app.engine.section_types import SectionType
from tests.section_fixture_content_hard import HARD_ID

GroundTruth = dict[str, SectionType]


def _truth(entries: list[tuple], row_sep: str, with_rows: bool = True) -> GroundTruth:
    kunci: GroundTruth = {}
    for jenis, teks, label in entries:
        if jenis == "pb" or (jenis == "row" and not with_rows):
            continue
        kunci[(row_sep.join(teks) if jenis == "row" else teks).strip()] = label
    return kunci


def truth_of(line: str, truth: GroundTruth) -> SectionType:
    """Label benar satu baris; baris hasil bungkus PDF dicari di dalam paragraf asalnya."""
    if line in truth:
        return truth[line]
    hits = {lab for teks, lab in truth.items() if " ".join(line.split()) in teks}
    if len(hits) != 1:
        raise KeyError(line)
    return hits.pop()


def build_hard_docx(path: str, entries: list[tuple] = HARD_ID) -> GroundTruth:
    doc = docx.Document()
    for jenis, kelompok in groupby(entries, key=lambda e: e[0]):
        item = list(kelompok)
        if jenis == "row":
            tabel = doc.add_table(rows=len(item), cols=len(item[0][1]))
            for i, (_, sel, _) in enumerate(item):
                for j, teks in enumerate(sel):
                    tabel.cell(i, j).text = teks
            continue
        for _, teks, _ in item:
            if jenis == "pb":
                doc.add_page_break()
                continue
            run = doc.add_paragraph().add_run(teks)
            run.bold = jenis in ("bh", "cover")
    doc.save(path)
    return _truth(entries, " | ")


def build_hard_plain(path: str, entries: list[tuple] = HARD_ID) -> GroundTruth:
    """Teks polos: judul dipisah baris kosong; tabel tidak disertakan."""
    baris = [t for j, t, _ in entries if j not in ("pb", "row")]
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n\n".join(baris))
    return _truth(entries, " ", with_rows=False)


def build_hard_pdf(path: str, entries: list[tuple] = HARD_ID, narrow: bool = False) -> GroundTruth:
    """Judul tebal satu poin lebih besar, tabel tanpa garis, paragraf panjang terbungkus.

    narrow=True meniru satu kolom jurnal dua kolom: huruf 10 pt, lebar teks sekitar 230 pt.
    """
    dasar = {"fontName": "Helvetica", "fontSize": 10 if narrow else 11, "leading": 14}
    gaya = {
        "p": ParagraphStyle("p", **dasar),
        "caption": ParagraphStyle("c", **dasar),
        "bh": ParagraphStyle("bh", **{**dasar, "fontName": "Helvetica-Bold", "fontSize": 12}),
        "cover": ParagraphStyle("cv", **{**dasar, "fontName": "Helvetica-Bold", "fontSize": 16}),
    }
    cerita: list = []
    for jenis, kelompok in groupby(entries, key=lambda e: e[0]):
        item = list(kelompok)
        if jenis == "row":
            cerita += [Table([list(e[1]) for e in item]), Spacer(1, 8)]
            continue
        for _, teks, _ in item:
            cerita.append(PageBreak() if jenis == "pb" else Paragraph(teks, gaya[jenis]))
    margin = 182 if narrow else 72
    SimpleDocTemplate(path, pagesize=A4, leftMargin=margin, rightMargin=margin,
                      title="Fixture", author="Fixture").build(cerita)
    return _truth(entries, " ")
