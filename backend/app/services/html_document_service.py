from __future__ import annotations

import html
import re
from html.parser import HTMLParser
from pathlib import Path
from typing import Any

from app.core.config import settings

_VOID_TAGS = frozenset({"br", "img"})
_ALLOWED_TAGS = frozenset({
    "p", "br", "strong", "b", "em", "i", "u", "h1", "h2", "h3", "ul", "ol", "li", "span", "div",
    "table", "thead", "tbody", "tr", "th", "td", "img",
})
_BLOCK_ALIGN_TAGS = frozenset({"p", "h1", "h2", "h3", "div", "li"})
_BLOCK_BREAK_TAGS = _BLOCK_ALIGN_TAGS | frozenset({"ul", "ol", "table"})
_SKIP_CONTENT_TAGS = frozenset({"script", "style", "iframe"})
_ALIGN_RE = re.compile(r"(?:^|;)\s*text-align\s*:\s*(left|center|right|justify)\s*(?:;|$)", re.IGNORECASE)
_ASSET_SRC_RE = re.compile(r"^/api/v1/reports/[0-9a-f-]+/assets/[a-zA-Z0-9_.\-]+(\?sig=[0-9a-f]+)?$")


def _extract_attrs(tag: str, attrs: list[tuple[str, str | None]]) -> str:
    parts: list[str] = []
    if tag in _BLOCK_ALIGN_TAGS:
        for k, v in attrs:
            if k.lower() == "style" and v and (m := _ALIGN_RE.search(v)):
                parts.append(f' style="text-align: {m.group(1).lower()}"')
                break
    if tag in ("th", "td"):
        for k, v in attrs:
            kl = k.lower()
            if kl in ("colspan", "rowspan") and v and v.strip().isdigit():
                parts.append(f' {kl}="{v.strip()}"')
    return "".join(parts)


def _extract_img_attrs(attrs: list[tuple[str, str | None]]) -> str | None:
    amap = {k.lower(): (v or "") for k, v in attrs}
    src = amap.get("src", "").strip()
    if not _ASSET_SRC_RE.match(src): return None
    alt = amap.get("alt", "").strip()
    return f' src="{html.escape(src, quote=True)}"' + (f' alt="{html.escape(alt, quote=True)}"' if alt else "")


class _HtmlParser(HTMLParser):
    def __init__(self, plain_mode: bool = False) -> None:
        super().__init__(convert_charrefs=True)
        self.plain_mode, self.out, self._skip_depth, self._stack, self._need_sep = plain_mode, [], 0, [], False

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        t = tag.lower()
        if t in _SKIP_CONTENT_TAGS: self._skip_depth += 1
        elif self._skip_depth > 0: return
        elif t == "br": self.out.append("\n" if self.plain_mode else "<br/>")
        elif self.plain_mode:
            if t in _BLOCK_BREAK_TAGS: self.out.append("\x00")
            elif t == "tr": self._need_sep = False
            elif t in ("td", "th") and self._need_sep: self.out.append(" | ")
        elif t == "img":
            if img_attrs := _extract_img_attrs(attrs): self.out.append(f"<img{img_attrs} />")
        elif t in _ALLOWED_TAGS:
            self.out.append(f"<{t}{_extract_attrs(t, attrs)}>")
            self._stack.append(t)

    def handle_startendtag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        t = tag.lower()
        if self._skip_depth == 0 and t not in _SKIP_CONTENT_TAGS:
            self.handle_starttag(t, attrs)
            if t not in _VOID_TAGS: self.handle_endtag(t)

    def handle_endtag(self, tag: str) -> None:
        t = tag.lower()
        if t in _SKIP_CONTENT_TAGS: self._skip_depth = max(0, self._skip_depth - 1)
        elif self._skip_depth > 0 or t in _VOID_TAGS: return
        elif self.plain_mode:
            if t in _BLOCK_BREAK_TAGS: self.out.append("\x00")
            elif t in ("td", "th"): self._need_sep = True
            elif t == "tr":
                self.out.append("\n")
                self._need_sep = False
        elif t in _ALLOWED_TAGS and t in self._stack:
            while self._stack:
                top = self._stack.pop()
                self.out.append(f"</{top}>")
                if top == t: break

    def handle_data(self, data: str) -> None:
        if self._skip_depth == 0 and data:
            self.out.append(data if self.plain_mode else html.escape(data, quote=False))

    def close(self) -> None:
        super().close()
        while self._stack: self.out.append(f"</{self._stack.pop()}>")


def sanitize_editor_html(raw_html: str) -> str:
    """Membersihkan HTML editor agar hanya menyisakan tag dan alignment yang aman."""
    if not raw_html: return ""
    parser = _HtmlParser(plain_mode=False)
    parser.feed(raw_html)
    parser.close()
    return "".join(parser.out)


def html_to_plain_text(html_str: str) -> str:
    """Mengekstrak teks polos dari HTML dengan mempertahankan jeda blok dan baris."""
    if not html_str: return ""
    parser = _HtmlParser(plain_mode=True)
    parser.feed(html_str)
    parser.close()
    blocks = [c for raw in "".join(parser.out).split("\x00") if (c := "\n".join(ln.strip() for ln in raw.split("\n")).strip())]
    return "\n\n".join(blocks)


def plain_text_to_html(text: str) -> str:
    """Mengonversi blok teks polos menjadi paragraf HTML yang aman."""
    if not text: return ""
    return "".join(f"<p>{html.escape(b.strip(), quote=False).replace(chr(10), '<br/>')}</p>" for b in text.split("\n\n") if b.strip())


def _sidecar_path(report_id: Any) -> Path | None:
    rid = Path(str(report_id)).name if report_id is not None else ""
    return (Path(settings.UPLOAD_DIR) / f"{rid}.revised.html") if rid else None


def load_revised_html(report_id: Any) -> str | None:
    """Memuat berkas HTML revisi sidecar jika tersedia."""
    path = _sidecar_path(report_id)
    if path is None or not path.is_file(): return None
    content = path.read_text(encoding="utf-8")
    return content if content.strip() else None


def save_revised_html(report_id: Any, html_str: str) -> str:
    """Menyimpan HTML revisi yang telah disanitasi ke berkas sidecar."""
    path = _sidecar_path(report_id)
    if path is None: raise ValueError("report_id tidak valid untuk penyimpanan sidecar HTML.")
    clean = sanitize_editor_html(html_str)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(clean, encoding="utf-8")
    return clean


def delete_revised_html(report_id: Any) -> None:
    """Menghapus berkas sidecar HTML revisi jika ada."""
    path = _sidecar_path(report_id)
    if path is not None and path.is_file(): path.unlink(missing_ok=True)
