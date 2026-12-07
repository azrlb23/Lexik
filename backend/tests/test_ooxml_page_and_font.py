from __future__ import annotations

import os
import sys
import uuid
from unittest.mock import patch

import docx
from docx.oxml import parse_xml
from docx.oxml.ns import nsdecls

BACKEND_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if BACKEND_DIR not in sys.path:
    sys.path.insert(0, BACKEND_DIR)

from app.services.ooxml_block_indexer import index_docx_blocks
from app.services.ooxml_page_grouper import detect_default_font, group_body_pages
from app.services.ooxml_run_stitcher import W_NS, apply_rich_inline_to_paragraph


def test_normal_rpr_fallback_without_default_or_based_on(tmp_path):
    docx_path = tmp_path / "norm.docx"
    doc = docx.Document()
    norm = doc.styles["Normal"].element
    norm.attrib.pop("{http://schemas.openxmlformats.org/wordprocessingml/2006/main}default", None)
    norm.append(parse_xml(f'<w:rPr {nsdecls("w")}><w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman"/></w:rPr>'))
    h1 = doc.styles["Heading1"].element
    if (bo := h1.find("{http://schemas.openxmlformats.org/wordprocessingml/2006/main}basedOn")) is not None:
        h1.remove(bo)
    doc.add_heading("Bab Satu", level=1)
    doc.add_paragraph("Isi paragraf biasa.")
    doc.save(docx_path)

    with patch("app.core.config.settings.UPLOAD_DIR", str(tmp_path)):
        blocks = [b for b in index_docx_blocks(docx_path, uuid.uuid4()) if b["block_id"].startswith("body:p:")]
    assert blocks[0]["style"]["fontFamily"] == "Times New Roman"
    assert blocks[1]["style"]["fontFamily"] == "Times New Roman"
    assert detect_default_font(blocks) == "Times New Roman"


def test_group_body_pages_breaks_and_limits():
    def _p(bid: str, text: str = "", pbb: bool = False, pba: bool = False, ff: str | None = None):
        return {"block_id": bid, "type": "paragraph", "text": text, "images": [], "style": {"pageBreakBefore": pbb, "pageBreakAfter": pba, "fontFamily": ff}}

    blocks = [
        _p("body:p:0", "Cover", ff="Times New Roman"),
        _p("body:p:1", "", pba=True),
        _p("body:p:2", "Daftar Isi", ff="Times New Roman"),
        _p("body:p:3", "Abstrak", pbb=True, ff="Times New Roman"),
        _p("body:p:4", "A" * 3600),
        _p("body:p:5", "Next"),
    ]
    pages = group_body_pages(blocks, max_blocks=28, max_chars=3600)
    assert [[b["block_id"] for b in p] for p in pages] == [
        ["body:p:0"],
        ["body:p:2"],
        ["body:p:3"],
        ["body:p:4"],
        ["body:p:5"],
    ]
    many = [_p(f"body:p:{i}", "x") for i in range(30)]
    assert [len(p) for p in group_body_pages(many, max_blocks=28, max_chars=3600)] == [28, 2]
    toc_32 = [_p(f"body:p:{i}", f"Bab {i} .... {i}") for i in range(32)]
    assert [len(p) for p in group_body_pages(toc_32)] == [32]


def test_chapter_break_and_toc_exclusion():
    def _p(bid: str, text: str, tl: bool = False):
        return {"block_id": bid, "type": "paragraph", "text": text, "images": [], "style": {"hasTabLeader": tl}}

    blocks = [
        _p("body:p:0", "BAB I\t4", tl=True),
        _p("body:p:1", "BAB II\t9", tl=True),
        _p("body:p:2", "BAB I\nPENDAHULUAN"),
        _p("body:p:3", "BAB II - Tinjauan Sistem " + ("x " * 70)),
        _p("body:p:4", "BAB II"),
        _p("body:p:5", "Isi Bab II"),
    ]
    pages = group_body_pages(blocks)
    assert [[b["block_id"] for b in p] for p in pages] == [
        ["body:p:0", "body:p:1"],
        ["body:p:2", "body:p:3"],
        ["body:p:4", "body:p:5"],
    ]


def test_float_twips_and_multilevel_lvltext(tmp_path):
    docx_path = tmp_path / "float_lvl.docx"
    doc = docx.Document()
    doc.add_paragraph("Dummy", style="List Number")
    np_el = doc.part.numbering_part.element
    ab = parse_xml(
        f'<w:abstractNum {nsdecls("w")} w:abstractNumId="99">'
        '<w:lvl w:ilvl="0"><w:start w:val="3"/><w:numFmt w:val="decimal"/><w:lvlText w:val="%1."/></w:lvl>'
        '<w:lvl w:ilvl="1"><w:start w:val="1"/><w:numFmt w:val="decimal"/><w:lvlText w:val="%1.%2."/></w:lvl>'
        '<w:lvl w:ilvl="2"><w:start w:val="1"/><w:numFmt w:val="decimal"/><w:lvlText w:val="%1.%2.%3."/></w:lvl>'
        '</w:abstractNum>'
    )
    nm = parse_xml(f'<w:num {nsdecls("w")} w:numId="99"><w:abstractNumId w:val="99"/></w:num>')
    np_el.append(ab)
    np_el.append(nm)
    p1 = doc.add_paragraph("Sub satu")
    p1._p.get_or_add_pPr().append(parse_xml(f'<w:numPr {nsdecls("w")}><w:ilvl w:val="1"/><w:numId w:val="99"/></w:numPr>'))
    p1._p.get_or_add_pPr().append(parse_xml(f'<w:ind {nsdecls("w")} w:left="283.4645669" w:hanging="283.4645669"/>'))
    p1._p.get_or_add_pPr().append(parse_xml(f'<w:spacing {nsdecls("w")} w:line="276.5" w:lineRule="auto"/>'))
    p2 = doc.add_paragraph("Sub dua")
    p2._p.get_or_add_pPr().append(parse_xml(f'<w:numPr {nsdecls("w")}><w:ilvl w:val="1"/><w:numId w:val="99"/></w:numPr>'))
    p3 = doc.add_paragraph("Sub tiga")
    p3._p.get_or_add_pPr().append(parse_xml(f'<w:numPr {nsdecls("w")}><w:ilvl w:val="2"/><w:numId w:val="99"/></w:numPr>'))
    doc.save(docx_path)

    with patch("app.core.config.settings.UPLOAD_DIR", str(tmp_path)):
        blocks = [b for b in index_docx_blocks(docx_path, uuid.uuid4()) if b["block_id"].startswith("body:p:")]
    assert [b["style"]["listPrefix"] for b in blocks[1:4]] == ["3.1. ", "3.2. ", "3.2.1. "]
    assert blocks[1]["style"]["marginLeftPt"] == 14.17
    assert blocks[1]["style"]["textIndentPt"] == -14.17
    assert blocks[1]["style"]["lineHeight"] == 1.15


def test_apply_rich_inline_replaces_hyperlink_toc_and_emits_tab():
    doc = docx.Document()
    p = doc.add_paragraph()
    p._p.append(parse_xml(f'<w:hyperlink {nsdecls("w")} w:anchor="_Toc1"><w:r><w:t>1.1. Lama</w:t><w:tab/><w:t>4</w:t></w:r></w:hyperlink>'))
    apply_rich_inline_to_paragraph(p._p, "1.1. Baru\t4")
    assert p.text == "1.1. Baru\t4" and "41.1." not in p.text
    assert len(p._p.findall(f".//{{{W_NS}}}tab")) == 1
    assert len(p._p.findall(f"{{{W_NS}}}hyperlink")) == 0
