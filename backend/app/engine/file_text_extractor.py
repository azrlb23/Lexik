from __future__ import annotations

import logging
import os

from app.engine.docx_extra_extractor import extract_docx_notes, extract_paragraph_full_text
from app.engine.pdf_text_cleaner import format_pdf_page_with_tables, strip_repeated_headers_footers

logger = logging.getLogger(__name__)


def extract_text_from_file(file_path: str, mime_type: str | None = None) -> str:
    """Extracts text content from PDF, DOCX, or plain text files."""
    if not os.path.exists(file_path):
        raise FileNotFoundError(f"File not found: {file_path}")

    ext = file_path.rsplit(".", 1)[-1].lower() if "." in file_path else ""

    # 1. Plain text
    if ext in ("txt", "text", "md") or (mime_type and "text/plain" in mime_type):
        for encoding in ("utf-8", "latin-1", "cp1252"):
            try:
                with open(file_path, encoding=encoding) as f:
                    return f.read()
            except UnicodeDecodeError:
                continue
        with open(file_path, encoding="utf-8", errors="replace") as f:
            return f.read()

    # 2. PDF extraction using pdfplumber
    if ext == "pdf" or (mime_type and "pdf" in mime_type):
        try:
            import pdfplumber

            with pdfplumber.open(file_path) as pdf:
                raw_pages = [format_pdf_page_with_tables(page) for page in pdf.pages]
            cleaned_pages = [p for p in strip_repeated_headers_footers(raw_pages) if p.strip()]
            if cleaned_pages:
                return "\n\n".join(cleaned_pages)
        except Exception as pdf_err:  # noqa: BLE001
            logger.debug("PDF extraction skipped: %s", pdf_err)

    # 3. DOCX extraction using python-docx
    if ext in ("docx", "doc") or (mime_type and "wordprocessingml" in mime_type):
        try:
            import docx
            from docx.table import Table

            doc = docx.Document(file_path)
            parts: list[str] = []
            for child in doc.element.body:
                tag = child.tag.rsplit("}", 1)[-1]
                if tag == "p":
                    txt = extract_paragraph_full_text(child)
                    if txt:
                        parts.append(txt)
                elif tag == "tbl":
                    for row in Table(child, doc).rows:
                        cells = [c.text.strip() for c in row.cells if c.text and c.text.strip()]
                        if cells:
                            parts.append(" | ".join(cells))
            notes = extract_docx_notes(file_path)
            if notes:
                parts.append("Catatan Kaki\n" + "\n".join(notes))
            if parts:
                return "\n\n".join(parts)
        except Exception as docx_err:  # noqa: BLE001
            logger.debug("DOCX extraction skipped: %s", docx_err)

    # Fallback binary text read
    try:
        with open(file_path, "rb") as f:
            return f.read().decode("utf-8", errors="replace")
    except Exception as e:  # noqa: BLE001
        return f"Error reading file content: {e}"
