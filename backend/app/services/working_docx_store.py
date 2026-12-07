from __future__ import annotations

import contextlib
import hashlib
import logging
import shutil
import zipfile
from pathlib import Path
from typing import Any

from app.core.config import settings

logger = logging.getLogger(__name__)
_MACRO_CT_REPLACEMENTS = (
    ("application/vnd.ms-word.document.macroEnabled.main+xml", "application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"),
    ("wordprocessingml.document.macroEnabled.main+xml", "wordprocessingml.document.main+xml"),
)


def _safe_rid(report_id: Any) -> str:
    return Path(str(report_id)).name if report_id is not None else ""


def _is_macro_entry(name: str) -> bool:
    low = name.lower()
    return low in ("word/vbaproject.bin", "word/vbadata.xml") or low.endswith(("/vbaproject.bin", "/vbadata.xml"))


def _clear_working_files(upload_dir: Path, rid: str) -> None:
    (upload_dir / f"{rid}.working.docx").unlink(missing_ok=True)
    (upload_dir / f"{rid}.revised.html").unlink(missing_ok=True)
    for pdf_file in upload_dir.glob(f"{rid}.*.pdf"):
        with contextlib.suppress(OSError): pdf_file.unlink(missing_ok=True)


def working_docx_path(report_id: Any) -> Path:
    """Mengembalikan path kanonis berkas kerja .working.docx milik laporan."""
    rid = _safe_rid(report_id)
    if not rid: raise ValueError("report_id tidak valid.")
    return Path(settings.UPLOAD_DIR) / f"{rid}.working.docx"


def original_source_path(report: Any) -> Path | None:
    """Mencari berkas sumber asli dari relasi report.audit_task.document."""
    doc = getattr(getattr(report, "audit_task", None), "document", None)
    if not doc: return None
    stored = getattr(doc, "stored_filename", None)
    for cand in (getattr(doc, "storage_path", None), (Path(settings.UPLOAD_DIR) / str(stored)) if stored else None):
        if cand and Path(str(cand)).is_file(): return Path(str(cand))
    return None


def strip_vba_macros(docx_path: Path) -> None:
    """Menghapus biner makro VBA dan menormalkan tipe konten .docm menjadi .docx bersih."""
    if not docx_path.is_file(): return
    with zipfile.ZipFile(docx_path, "r") as zin:
        names = zin.namelist()
        ct_bytes = zin.read("[Content_Types].xml") if "[Content_Types].xml" in names else b""
        has_macro_ct = b"macroEnabled.main+xml" in ct_bytes
        if not any(_is_macro_entry(n) for n in names) and not has_macro_ct: return
        tmp_path = docx_path.with_suffix(".docx.tmp")
        try:
            with zipfile.ZipFile(tmp_path, "w", compression=zipfile.ZIP_DEFLATED) as zout:
                for item in zin.infolist():
                    if _is_macro_entry(item.filename): continue
                    data = zin.read(item.filename)
                    if item.filename == "[Content_Types].xml" and has_macro_ct:
                        txt = data.decode("utf-8", errors="replace")
                        for old_ct, new_ct in _MACRO_CT_REPLACEMENTS: txt = txt.replace(old_ct, new_ct)
                        data = txt.encode("utf-8")
                    zout.writestr(item.filename, data)
            tmp_path.replace(docx_path)
        finally: tmp_path.unlink(missing_ok=True)


def _convert_pdf_to_docx(src: Path, dest: Path) -> bool:
    from pdf2docx import Converter
    cv = None
    try:
        cv = Converter(str(src))
        cv.convert(str(dest))
        return dest.is_file()
    except Exception as exc:  # noqa: BLE001
        logger.warning("Gagal mengonversi PDF ke DOCX (%s): %s", src.name, exc)
        dest.unlink(missing_ok=True)
        return False
    finally:
        if cv is not None:
            with contextlib.suppress(Exception): cv.close()


def _create_docx_from_text(src: Path, dest: Path) -> None:
    import docx
    doc = docx.Document()
    for line in src.read_text(encoding="utf-8", errors="replace").splitlines() or [""]: doc.add_paragraph(line)
    doc.save(str(dest))


def ensure_working_docx(report: Any) -> Path | None:
    """Memastikan berkas .working.docx tersedia dengan mengkloning atau mengonversi sumber asli."""
    rid = _safe_rid(getattr(report, "id", None))
    if not rid: return None
    dest = working_docx_path(rid)
    if dest.is_file(): return dest
    src = original_source_path(report)
    if src is None: return None
    dest.parent.mkdir(parents=True, exist_ok=True)
    ext = src.suffix.lower()
    if ext in (".docx", ".docm"):
        shutil.copy2(src, dest)
        strip_vba_macros(dest)
    elif ext == ".pdf" and not _convert_pdf_to_docx(src, dest):
        return None
    elif ext in (".txt", ".md"):
        _create_docx_from_text(src, dest)
    elif ext != ".pdf":
        return None
    return dest if dest.is_file() else None


def reset_working_docx(report: Any) -> Path | None:
    """Menghapus salinan kerja serta cache pratinjau lalu membangun ulang dari sumber asli."""
    rid = _safe_rid(getattr(report, "id", None))
    if not rid: return None
    _clear_working_files(Path(settings.UPLOAD_DIR), rid)
    return ensure_working_docx(report)


def working_docx_hash(report_id: Any) -> str | None:
    """Mengembalikan 16 karakter heksadesimal awal SHA-256 berkas .working.docx."""
    rid = _safe_rid(report_id)
    path = working_docx_path(rid) if rid else None
    if not path or not path.is_file(): return None
    with path.open("rb") as fh:
        return hashlib.file_digest(fh, "sha256").hexdigest()[:16]


def delete_working_artifacts(report_id: Any) -> None:
    """Menghapus berkas .working.docx, cache PDF, HTML revisi, dan folder aset laporan."""
    rid = _safe_rid(report_id)
    if not rid: return
    upload_dir = Path(settings.UPLOAD_DIR)
    _clear_working_files(upload_dir, rid)
    shutil.rmtree(upload_dir / f"{rid}_assets", ignore_errors=True)
