from __future__ import annotations

import os

from app.engine.docx_line_records import docx_structured_text
from app.engine.pdf_line_records import pdf_structured_text
from app.engine.section_lines import StructuredText, plain_structured


def _read_plain_text(file_path: str) -> str:
    for encoding in ("utf-8", "latin-1", "cp1252"):
        try:
            with open(file_path, encoding=encoding) as f:
                return f.read()
        except UnicodeDecodeError:
            continue
    with open(file_path, encoding="utf-8", errors="replace") as f:
        return f.read()


def extract_structured_text(file_path: str, mime_type: str | None = None) -> StructuredText:
    """Mengekstrak teks PDF, DOCX, atau teks polos beserta catatan baris."""
    if not os.path.exists(file_path):
        raise FileNotFoundError(f"File not found: {file_path}")

    ext = file_path.rsplit(".", 1)[-1].lower() if "." in file_path else ""

    if ext in ("txt", "text", "md") or (mime_type and "text/plain" in mime_type):
        return plain_structured(_read_plain_text(file_path))

    if ext == "pdf" or (mime_type and "pdf" in mime_type):
        result = pdf_structured_text(file_path)
        if result is not None:
            return result

    if ext in ("docx", "doc") or (mime_type and "wordprocessingml" in mime_type):
        result = docx_structured_text(file_path)
        if result is not None:
            return result

    # Cadangan: baca biner sebagai teks
    try:
        with open(file_path, "rb") as f:
            return plain_structured(f.read().decode("utf-8", errors="replace"))
    except Exception as e:  # noqa: BLE001
        return plain_structured(f"Error reading file content: {e}")


def extract_text_from_file(file_path: str, mime_type: str | None = None) -> str:
    """Mengekstrak teks PDF, DOCX, atau teks polos (tanpa catatan baris)."""
    return extract_structured_text(file_path, mime_type).text
