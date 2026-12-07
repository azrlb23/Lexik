from __future__ import annotations

import contextlib
import hashlib
import logging
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
from typing import Any

from app.core.config import settings
from app.services.ooxml_toc_guard import mark_update_fields_if_safe
from app.services.working_docx_store import working_docx_hash

logger = logging.getLogger(__name__)
_MACOS_SOFFICE = "/Applications/LibreOffice.app/Contents/MacOS/soffice"
_MIN_PDF_BYTES = 100


def find_soffice_binary() -> str | None:
    """Mencari executable LibreOffice soffice pada PATH atau lokasi standar macOS."""
    for name in ("soffice", "libreoffice"):
        if found := shutil.which(name):
            return found
    if Path(_MACOS_SOFFICE).is_file() and os.access(_MACOS_SOFFICE, os.X_OK):
        return _MACOS_SOFFICE
    return None


def _file_hash_prefix(path: Path) -> str:
    with path.open("rb") as fh:
        return hashlib.file_digest(fh, "sha256").hexdigest()[:16]


def _cleanup_old_pdf_caches(upload_dir: Path, rid: str, keep: Path) -> None:
    for old_pdf in upload_dir.glob(f"{rid}.*.pdf"):
        if old_pdf != keep:
            with contextlib.suppress(OSError):
                old_pdf.unlink(missing_ok=True)


def _find_generated_pdf(out_dir: Path, stem: str) -> Path | None:
    expected = out_dir / f"{stem}.pdf"
    if expected.is_file() and expected.stat().st_size > _MIN_PDF_BYTES:
        return expected
    for cand in out_dir.glob("*.pdf"):
        if cand.is_file() and cand.stat().st_size > _MIN_PDF_BYTES:
            return cand
    return None


def convert_docx_to_pdf_cached(docx_path: Path, report_id: Any) -> Path | None:
    """Mengonversi DOCX ke PDF via LibreOffice headless dengan cache berbasis hash revisi."""
    if not docx_path or not docx_path.is_file():
        return None
    rid = Path(str(report_id)).name if report_id is not None else ""
    if not rid:
        return None

    rev_hash = working_docx_hash(rid) or _file_hash_prefix(docx_path)
    upload_dir = Path(settings.UPLOAD_DIR)
    target = upload_dir / f"{rid}.{rev_hash}.pdf"
    if target.is_file() and target.stat().st_size > _MIN_PDF_BYTES:
        return target

    soffice = find_soffice_binary()
    if not soffice:
        return None

    with contextlib.suppress(Exception):
        mark_update_fields_if_safe(docx_path)

    prof_dir = tempfile.mkdtemp(prefix="lo_prof_")
    out_dir = tempfile.mkdtemp(prefix="lo_out_")
    try:
        cmd = [
            soffice,
            "--headless",
            "--norestore",
            "--nolockcheck",
            f"-env:UserInstallation=file://{prof_dir}",
            "--convert-to",
            "pdf:writer_pdf_Export",
            "--outdir",
            out_dir,
            str(docx_path),
        ]
        proc = subprocess.run(cmd, timeout=90, check=False, capture_output=True)
        generated = _find_generated_pdf(Path(out_dir), docx_path.stem)
        if generated is None:
            logger.warning("Konversi LibreOffice gagal (rc=%s): %s", proc.returncode, (proc.stderr or b"")[:240])
            return None
        upload_dir.mkdir(parents=True, exist_ok=True)
        shutil.move(str(generated), str(target))
        _cleanup_old_pdf_caches(upload_dir, rid, target)
        return target if target.is_file() else None
    except (subprocess.TimeoutExpired, OSError) as exc:
        logger.warning("Gagal menjalankan LibreOffice headless: %s", exc)
        return None
    finally:
        shutil.rmtree(prof_dir, ignore_errors=True)
        shutil.rmtree(out_dir, ignore_errors=True)
