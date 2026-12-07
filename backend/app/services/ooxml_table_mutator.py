from __future__ import annotations

import copy
from pathlib import Path
from typing import Any

import docx
from lxml import etree

from app.services.ooxml_run_stitcher import W_NS, apply_rich_inline_to_paragraph

_P_TAG = f"{{{W_NS}}}p"
_T_TAG = f"{{{W_NS}}}t"
_TR_TAG = f"{{{W_NS}}}tr"
_TC_TAG = f"{{{W_NS}}}tc"
_TBL_GRID_TAG = f"{{{W_NS}}}tblGrid"
_GRID_COL_TAG = f"{{{W_NS}}}gridCol"


def _clear_cell_text(tc_elem: Any) -> None:
    for t in tc_elem.findall(f".//{_T_TAG}"):
        t.text = ""


def update_table_cell(
    docx_path: Path, tbl_idx: int, row_idx: int, col_idx: int, rich_html: str
) -> bool:
    """Memperbarui isi sel tabel DOCX lewat bedah paragraf pertama tanpa merusak tcPr."""
    doc = docx.Document(str(docx_path))
    if not (0 <= tbl_idx < len(doc.tables)):
        return False
    tbl = doc.tables[tbl_idx]
    if not (0 <= row_idx < len(tbl.rows)):
        return False
    row = tbl.rows[row_idx]
    if not (0 <= col_idx < len(row.cells)):
        return False
    tc_el = row.cells[col_idx]._tc
    p_el = tc_el.find(_P_TAG)
    if p_el is None:
        p_el = etree.SubElement(tc_el, _P_TAG)
    apply_rich_inline_to_paragraph(p_el, rich_html)
    doc.save(str(docx_path))
    return True


def _add_row(rows: list[Any], index: int) -> bool:
    if not rows:
        return False
    ref_idx = max(0, min(index, len(rows) - 1))
    new_tr = copy.deepcopy(rows[ref_idx])
    for tc in new_tr.findall(_TC_TAG):
        _clear_cell_text(tc)
    rows[ref_idx].addnext(new_tr)
    return True


def _delete_row(tbl_el: Any, rows: list[Any], index: int) -> bool:
    if len(rows) <= 1 or not (0 <= index < len(rows)):
        return False
    tbl_el.remove(rows[index])
    return True


def _add_col(tbl_el: Any, rows: list[Any], index: int) -> bool:
    if not rows:
        return False
    tbl_grid = tbl_el.find(_TBL_GRID_TAG)
    if tbl_grid is not None:
        grid_cols = tbl_grid.findall(_GRID_COL_TAG)
        if grid_cols:
            g_idx = max(0, min(index, len(grid_cols) - 1))
            grid_cols[g_idx].addnext(copy.deepcopy(grid_cols[g_idx]))
    for tr in rows:
        tcs = tr.findall(_TC_TAG)
        if not tcs:
            continue
        c_idx = max(0, min(index, len(tcs) - 1))
        new_tc = copy.deepcopy(tcs[c_idx])
        _clear_cell_text(new_tc)
        tcs[c_idx].addnext(new_tc)
    return True


def _delete_col(tbl_el: Any, rows: list[Any], index: int) -> bool:
    if not rows:
        return False
    tbl_grid = tbl_el.find(_TBL_GRID_TAG)
    grid_cols = tbl_grid.findall(_GRID_COL_TAG) if tbl_grid is not None else []
    cols = len(grid_cols) if grid_cols else len(rows[0].findall(_TC_TAG))
    if cols <= 1 or not (0 <= index < cols):
        return False
    if tbl_grid is not None and 0 <= index < len(grid_cols):
        tbl_grid.remove(grid_cols[index])
    for tr in rows:
        tcs = tr.findall(_TC_TAG)
        if 0 <= index < len(tcs):
            tr.remove(tcs[index])
    return True


def mutate_table_structure(docx_path: Path, tbl_idx: int, action: str, index: int) -> bool:
    """Menambah atau menghapus baris/kolom tabel DOCX sambil menjaga trPr dan tcPr."""
    doc = docx.Document(str(docx_path))
    if not (0 <= tbl_idx < len(doc.tables)):
        return False
    tbl_el = doc.tables[tbl_idx]._tbl
    rows = tbl_el.findall(_TR_TAG)
    handlers = {
        "add_row": lambda: _add_row(rows, index),
        "delete_row": lambda: _delete_row(tbl_el, rows, index),
        "add_col": lambda: _add_col(tbl_el, rows, index),
        "delete_col": lambda: _delete_col(tbl_el, rows, index),
    }
    fn = handlers.get(action)
    if fn is None or not fn():
        return False
    doc.save(str(docx_path))
    return True
