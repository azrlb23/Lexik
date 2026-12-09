"""Tests for scripts/section_report.py CLI section inspection tool."""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

from tests.section_fixtures import build_thesis_docx

_BACKEND_DIR = Path(__file__).resolve().parents[1]
_SCRIPT_PATH = _BACKEND_DIR / "scripts" / "section_report.py"


def _run_cli(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(_SCRIPT_PATH), *args],
        cwd=str(_BACKEND_DIR),
        capture_output=True,
        text=True,
        check=False,
    )


def test_section_report_outline_and_lines(tmp_path: Path) -> None:
    docx_path = tmp_path / "thesis_sample.docx"
    build_thesis_docx(str(docx_path))

    res = _run_cli(str(docx_path))
    assert res.returncode == 0, res.stderr
    idx_abs = res.stdout.find("ABSTRAK")
    idx_pen = res.stdout.find("PENDAHULUAN")
    idx_dp = res.stdout.find("DAFTAR_PUSTAKA")
    assert idx_abs != -1 and idx_pen != -1 and idx_dp != -1
    assert idx_abs < idx_pen < idx_dp
    assert "Lines (" not in res.stdout

    res_lines = _run_cli(str(docx_path), "--lines")
    assert res_lines.returncode == 0, res_lines.stderr
    assert "Lines (" in res_lines.stdout
    assert "JUDUL_BAGIAN" in res_lines.stdout
    assert "@" in res_lines.stdout


def test_section_report_missing_file(tmp_path: Path) -> None:
    missing = tmp_path / "does_not_exist.docx"
    res = _run_cli(str(missing))
    assert res.returncode != 0
    assert res.stderr.strip() != ""
