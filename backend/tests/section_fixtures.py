"""Pembangun fixture skripsi sintetis (DOCX, PDF, teks polos) beserta kunci jawaban."""
from __future__ import annotations

from itertools import groupby

import docx
from docx.shared import Pt
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from app.engine.section_types import SectionType
from tests.section_fixture_content_en import THESIS_EN
from tests.section_fixture_content_id import THESIS_ID

GroundTruth = dict[str, SectionType]
HEADER_TEXT = "Skripsi Contoh Universitas"
_PLAIN_LINES = [
    "Penelitian ini mengkaji layanan akademik di kampus.",
    "Hasilnya menunjukkan waktu layanan yang lebih singkat.",
    "Responden menilai sistem baru lebih mudah dipakai.",
]


def _truth(entries: list[tuple], row_sep: str) -> GroundTruth:
    kunci: GroundTruth = {}
    for jenis, teks, label in entries:
        if jenis == "pb":
            continue
        baris = row_sep.join(teks) if jenis == "row" else teks
        if jenis in ("h1", "h2"):
            label = SectionType.JUDUL_BAGIAN  # semua judul berlabel JUDUL_BAGIAN
        if kunci.setdefault(baris.strip(), label) != label:
            raise ValueError(f"Label bentrok untuk baris: {baris}")
    return kunci


def _build_docx(path: str, entries: list[tuple]) -> GroundTruth:
    doc = docx.Document()
    ukuran = {"Normal": 12, "Heading 1": 16, "Heading 2": 14, "Title": 20}
    for nama, pt in ukuran.items():
        doc.styles[nama].font.size = Pt(pt)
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
            elif jenis in ("h1", "h2"):
                doc.add_heading(teks, level=int(jenis[1]))
            elif jenis == "title":
                doc.add_paragraph(teks, style="Title")
            else:
                doc.add_paragraph(teks)
    doc.save(path)
    return _truth(entries, " | ")


def build_thesis_docx(path: str) -> GroundTruth:
    return _build_docx(path, THESIS_ID)


def build_english_thesis_docx(path: str) -> GroundTruth:
    return _build_docx(path, THESIS_EN)


def build_plain_text(path: str) -> GroundTruth:
    """Teks polos tanpa judul: semua baris berlabel UMUM."""
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n\n".join(_PLAIN_LINES))
    return {baris: SectionType.UMUM for baris in _PLAIN_LINES}


def _pdf_styles() -> dict[str, ParagraphStyle]:
    dasar = {"fontName": "Helvetica", "fontSize": 11, "leading": 15}
    tebal = {"fontName": "Helvetica-Bold"}
    return {
        "p": ParagraphStyle("p", **dasar),
        "caption": ParagraphStyle("c", **{**dasar, "fontSize": 10}),
        "h1": ParagraphStyle("h1", **{**dasar, **tebal, "fontSize": 17, "leading": 24}),
        "h2": ParagraphStyle("h2", **{**dasar, **tebal, "fontSize": 13, "leading": 20}),
        "title": ParagraphStyle("t", **{**dasar, **tebal, "fontSize": 20, "leading": 28}),
    }


def _pdf_page(canvas, _doc) -> None:
    """Header dan footer berulang di setiap halaman."""
    canvas.setFont("Helvetica", 9)
    canvas.drawString(72, A4[1] - 40, HEADER_TEXT)
    canvas.drawString(72, 30, f"Skripsi Contoh Halaman {canvas.getPageNumber()}")


def build_thesis_pdf(path: str) -> GroundTruth:
    gaya = _pdf_styles()
    cerita: list = []
    for jenis, kelompok in groupby(THESIS_ID, key=lambda e: e[0]):
        item = list(kelompok)
        if jenis == "row":
            tabel = Table([list(e[1]) for e in item])
            tabel.setStyle(TableStyle([("GRID", (0, 0), (-1, -1), 0.5, "black")]))
            cerita += [tabel, Spacer(1, 8)]
            continue
        for _, teks, _ in item:
            cerita.append(PageBreak() if jenis == "pb" else Paragraph(teks, gaya[jenis]))
    SimpleDocTemplate(path, pagesize=A4, title="Fixture", author="Fixture").build(
        cerita, onFirstPage=_pdf_page, onLaterPages=_pdf_page
    )
    return _truth(THESIS_ID, " ")
