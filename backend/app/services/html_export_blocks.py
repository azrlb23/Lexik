from __future__ import annotations

from html.parser import HTMLParser
from types import SimpleNamespace

from app.services.html_document_service import sanitize_editor_html

_INLINE_MAP = {"strong": "b", "b": "b", "em": "i", "i": "i", "u": "u"}
_HEADING_TAGS = frozenset({"h1", "h2", "h3"})
_VALID_ALIGNS = frozenset({"left", "center", "right", "justify"})


def _blk(kind: str, tag: str, align: str | None = None, list_id: int = 0, src: str = "") -> SimpleNamespace:
    return SimpleNamespace(kind=kind, tag=tag, align=align, list_id=list_id, runs=[], src=src, rows=[])


def _parse_align(attrs: list[tuple[str, str | None]]) -> str | None:
    for k, v in attrs:
        if k.lower() == "style" and v and "text-align:" in v.lower():
            val = v.lower().split("text-align:", 1)[1].split(";", 1)[0].strip()
            return val if val in _VALID_ALIGNS else None
    return None


class _BlockParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.blocks, self._cur, self._inline, self._lists, self._list_seq = [], None, [], [], 0
        self._tbl, self._row, self._cell = None, None, None

    def _flush(self) -> None:
        if self._cur and any(t == "\n" or t.strip() for t, _ in self._cur.runs): self.blocks.append(self._cur)
        self._cur = None

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        t = tag.lower()
        if t in _INLINE_MAP: self._inline.append(_INLINE_MAP[t])
        elif t == "br":
            if self._cell is not None: self._cell[1].append(("\n", frozenset(self._inline)))
            else:
                if self._cur is None: self._cur = _blk("p", "p")
                self._cur.runs.append(("\n", frozenset(self._inline)))
        elif t == "table":
            self._flush()
            self._tbl = _blk("table", "table")
        elif self._tbl is not None:
            if t == "tr": self._row = []
            elif t in ("th", "td") and self._row is not None: self._cell = (t == "th", [])
            elif t in ("p", "div") and self._cell is not None and self._cell[1]: self._cell[1].append(("\n", frozenset()))
        elif t == "img":
            if src := next((v for k, v in attrs if k.lower() == "src" and v), ""):
                self._flush()
                self.blocks.append(_blk("img", "img", src=src))
        elif t in ("ul", "ol"):
            self._flush()
            self._list_seq += 1
            self._lists.append((t, self._list_seq))
        elif t == "li":
            self._flush()
            lt, lid = self._lists[-1] if self._lists else ("ul", 0)
            self._cur = _blk("ol_li" if lt == "ol" else "ul_li", "li", _parse_align(attrs), lid)
        elif t in _HEADING_TAGS or t in ("p", "div"):
            align = _parse_align(attrs)
            if self._cur and self._cur.tag == "li" and t in ("p", "div"):
                if self._cur.runs: self._cur.runs.append(("\n", frozenset()))
                self._cur.align = self._cur.align or align
                return
            self._flush()
            self._cur = _blk(t if t in _HEADING_TAGS else "p", t, align)

    def handle_startendtag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag.lower() in ("br", "img"): self.handle_starttag(tag, attrs)

    def handle_endtag(self, tag: str) -> None:
        t = tag.lower()
        if t in _INLINE_MAP:
            idx = next((i for i in range(len(self._inline) - 1, -1, -1) if self._inline[i] == _INLINE_MAP[t]), -1)
            if idx >= 0: self._inline.pop(idx)
        elif self._tbl is not None:
            if t in ("th", "td") and self._cell is not None and self._row is not None:
                self._row.append(self._cell)
                self._cell = None
            elif t == "tr" and self._row is not None:
                if self._row: self._tbl.rows.append(self._row)
                self._row = None
            elif t == "table":
                if self._tbl.rows: self.blocks.append(self._tbl)
                self._tbl = self._row = self._cell = None
        elif t in ("ul", "ol") and self._lists:
            self._flush()
            self._lists.pop()
        elif t == "li" or (self._cur and self._cur.tag == t): self._flush()

    def handle_data(self, data: str) -> None:
        if not data: return
        if self._cell is not None: self._cell[1].append((data, frozenset(self._inline)))
        elif self._cur is not None or data.strip():
            if self._cur is None: self._cur = _blk("p", "p")
            self._cur.runs.append((data, frozenset(self._inline)))

    def close(self) -> None:
        super().close()
        self._flush()


def parse_export_blocks(html_str: str) -> list[SimpleNamespace]:
    """Mengurai HTML editor menjadi daftar blok terstruktur untuk ekspor."""
    parser = _BlockParser()
    parser.feed(sanitize_editor_html(html_str or ""))
    parser.close()
    return parser.blocks
