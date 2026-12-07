from __future__ import annotations

import os
import sys
import uuid
from unittest.mock import patch

import docx
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls
from docx.shared import Inches, Pt, RGBColor
from PIL import Image

BACKEND_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if BACKEND_DIR not in sys.path: sys.path.insert(0, BACKEND_DIR)

from app.services.ooxml_block_indexer import index_docx_blocks
from app.services.ooxml_block_locator import find_block_element
from app.services.ooxml_run_stitcher import W_NS, apply_rich_inline_to_paragraph, patch_sentence_in_docx, split_paragraph_preserving_style, stitch_replace_in_paragraph
from app.services.ooxml_table_mutator import mutate_table_structure, update_table_cell
from app.services.ooxml_toc_guard import mark_update_fields_if_safe


def _make_png(path) -> None:
    Image.new("RGB", (96, 48), color=(30, 100, 200)).save(path)


def test_split_run_replacement_preserves_rpr_and_inline_image(tmp_path):
    img_path, docx_path = tmp_path / "pic.png", tmp_path / "split.docx"
    _make_png(img_path)
    doc = docx.Document()
    p = doc.add_paragraph()
    p.add_run("Hello ")
    r_bold = p.add_run("Veri")
    r_bold.bold = True
    r_bold.font.name = "Georgia"
    p.add_run("Text")
    p.add_run().add_picture(str(img_path), width=Inches(1.0))
    doc.save(docx_path)

    doc2 = docx.Document(str(docx_path))
    p2 = doc2.paragraphs[0]
    assert stitch_replace_in_paragraph(p2._p, "VeriText", "SmartText") is True
    assert (p2.runs[0].text, p2.runs[1].text, p2.runs[2].text) == ("Hello ", "SmartText", "")
    assert p2.runs[1].bold is True and p2.runs[1].font.name == "Georgia"
    assert len(p2._p.findall(f".//{{{W_NS}}}drawing")) == 1
    assert patch_sentence_in_docx(docx_path, "VeriText", "PatchedText") is True
    assert "PatchedText" in docx.Document(str(docx_path)).paragraphs[0].text


def test_apply_rich_inline_and_split_preserving_style(tmp_path):
    img_path = tmp_path / "tiny.png"
    _make_png(img_path)
    doc = docx.Document()
    p = doc.add_paragraph()
    p.add_run("Base").font.name = "Times New Roman"
    p.add_run().add_picture(str(img_path), width=Inches(1.0))
    apply_rich_inline_to_paragraph(p._p, "<b>Tebal</b> <i>Miring</i> <u>Garis</u>")
    assert len(p._p.findall(f".//{{{W_NS}}}drawing")) == 1
    tr = [rn for rn in p.runs if rn.text]
    assert (tr[0].text, tr[0].bold, tr[2].italic, tr[4].underline) == ("Tebal", True, True, True)
    split_paragraph_preserving_style(p._p, ["Bagian <b>Satu</b>", "Bagian <i>Dua</i>"])
    assert len(doc.paragraphs) == 2 and doc.paragraphs[1].runs[1].italic is True


def test_mutate_table_structure_preserves_tcpr_shading(tmp_path):
    docx_path = tmp_path / "tbl.docx"
    doc = docx.Document()
    tbl = doc.add_table(rows=2, cols=2)
    for c_i in range(2):
        tbl.cell(0, c_i)._tc.get_or_add_tcPr().append(parse_xml(f'<w:shd {nsdecls("w")} w:fill="D9E2F3"/>'))
        tbl.cell(0, c_i).text, tbl.cell(1, c_i).text = f"H{c_i}", f"V{c_i}"
    doc.save(docx_path)

    assert mutate_table_structure(docx_path, 0, "add_row", 0) is True
    assert mutate_table_structure(docx_path, 0, "add_col", 0) is True
    assert update_table_cell(docx_path, 0, 1, 1, "<b>Baru</b>") is True
    d = docx.Document(str(docx_path))
    assert (len(d.tables[0].rows), len(d.tables[0].columns)) == (3, 3)
    assert d.tables[0].cell(0, 1)._tc.find(f".//{{{W_NS}}}shd").get(f"{{{W_NS}}}fill") == "D9E2F3"
    assert d.tables[0].cell(1, 1).text == "Baru"
    assert mutate_table_structure(docx_path, 0, "delete_col", 2) and mutate_table_structure(docx_path, 0, "delete_row", 2)
    d2 = docx.Document(str(docx_path))
    assert (len(d2.tables[0].rows), len(d2.tables[0].columns)) == (2, 2)


def test_toc_guard_static_vs_genuine_fields(tmp_path):
    static_path, field_path = tmp_path / "static_toc.docx", tmp_path / "field_toc.docx"
    d1 = docx.Document()
    d1.add_paragraph("Daftar Isi\nBab 1 ........ 1")
    d1.save(static_path)
    assert mark_update_fields_if_safe(static_path) is False
    d2 = docx.Document()
    instr = OxmlElement("w:instrText")
    instr.text = ' TOC \\o "1-3" \\h \\z \\u '
    d2.add_paragraph().add_run()._r.append(instr)
    d2.save(field_path)
    assert mark_update_fields_if_safe(field_path) is True
    uf = docx.Document(str(field_path)).settings.element.find(f"{{{W_NS}}}updateFields")
    assert uf is not None and uf.get(f"{{{W_NS}}}val") == "true"


def test_index_docx_blocks_returns_regions_and_css_metrics(tmp_path):
    img_path, docx_path = tmp_path / "fig.png", tmp_path / "full.docx"
    _make_png(img_path)
    doc = docx.Document()
    doc.sections[0].header.paragraphs[0].text = "Header Uji"
    doc.sections[0].footer.paragraphs[0].text = "Footer Uji"
    p = doc.add_paragraph()
    p.paragraph_format.left_indent, p.paragraph_format.right_indent, p.paragraph_format.first_line_indent = Pt(36), Pt(18), Pt(-18)
    rn = p.add_run("Paragraf Indent")
    rn.font.name, rn.font.size, rn.bold, rn.italic, rn.font.color.rgb = "Calibri", Pt(11), True, True, RGBColor(0x1A, 0x2B, 0x3C)
    doc.add_picture(str(img_path), width=Inches(1.0))
    tbl = doc.add_table(rows=2, cols=2)
    tbl.cell(0, 0)._tc.get_or_add_tcPr().append(parse_xml(f'<w:shd {nsdecls("w")} w:fill="EFEFEF"/>'))
    tbl.cell(0, 0).text, tbl.cell(1, 0).text = "Judul", "Isi"
    doc.save(docx_path)

    with patch("app.core.config.settings.UPLOAD_DIR", str(tmp_path)):
        blocks = index_docx_blocks(docx_path, uuid.uuid4())
    ids = [b["block_id"] for b in blocks]
    for prefix in ("hdr:", "body:p:", "body:tbl:", "ftr:"): assert any(i.startswith(prefix) for i in ids)
    bp0, bp1, bt0 = (next(b for b in blocks if b["block_id"] == k) for k in ("body:p:0", "body:p:1", "body:tbl:0"))
    assert (bp0["style"]["marginLeftPt"], bp0["style"]["marginRightPt"], bp0["style"]["textIndentPt"]) == (36.0, 18.0, -18.0)
    assert (bp0["style"]["fontFamily"], bp0["style"]["fontSizePt"], bp0["style"]["fontWeight"], bp0["style"]["fontStyle"], bp0["style"]["color"]) == ("Calibri", 11.0, "700", "italic", "#1A2B3C")
    assert len(bp1["images"]) == 1 and bp1["images"][0]["widthPx"] == 96
    assert bt0["rows"][0][0]["bgHex"] == "#EFEFEF" and sum(bt0["colWidthsPct"]) > 99.0


def test_sdt_toc_pbdr_and_sequential_numbering(tmp_path):
    docx_path = tmp_path / "fidelity.docx"
    doc = docx.Document()
    p_bdr = doc.add_paragraph()
    p_bdr._p.get_or_add_pPr().append(parse_xml(f'<w:pBdr {nsdecls("w")}><w:top w:val="single" w:sz="18" w:color="auto"/></w:pBdr>'))
    sdt = parse_xml(f'<w:sdt {nsdecls("w")}><w:sdtContent><w:p><w:r><w:t>Daftar Isi</w:t><w:tab/><w:t>1</w:t></w:r></w:p><w:p><w:r><w:t>BAB I</w:t><w:tab/><w:t>4</w:t></w:r></w:p></w:sdtContent></w:sdt>')
    doc.element.body.insert(1, sdt)
    for txt in ("Satu", "Dua", "Tiga"): doc.add_paragraph(txt, style="List Number")
    doc.add_heading("Modul 2", level=1)
    doc.add_paragraph("Ulang Satu", style="List Number")
    doc.add_paragraph("Butir", style="List Bullet")
    doc.add_page_break()
    doc.save(docx_path)
    with patch("app.core.config.settings.UPLOAD_DIR", str(tmp_path)):
        blocks = [b for b in index_docx_blocks(docx_path, uuid.uuid4()) if b["block_id"].startswith("body:p:")]
    assert blocks[0]["text"] == "" and blocks[0]["style"]["borderTop"] == "3px solid #14111C"
    assert (blocks[1]["text"], blocks[2]["text"]) == ("Daftar Isi\t1", "BAB I\t4")
    assert find_block_element(docx.Document(str(docx_path)), blocks[1]["block_id"]) is not None
    assert [b["style"]["listPrefix"] for b in blocks[3:8]] == ["1. ", "2. ", "3. ", None, "1. "]
    assert blocks[8]["style"]["listPrefix"] == "\u2022 " and blocks[9]["style"]["pageBreakAfter"] is True
