from __future__ import annotations

import re
from typing import Any

from app.engine.bibliography_parser import BibliographyEntry, extract_doi, extract_title_query
from app.engine.citation_verifier import CitationVerifier

MAX_REFERENCES = 12
_YEAR_RE = re.compile(r"\b(19\d{2}|20\d{2})[a-z]?\b")
_BULLET_RE = re.compile(r"^\s*(?:>\s*)*(?:(?:[-*\u2022]|\d{1,3}[.)]|\[\d+\])\s+)?")
_MARKER_RE = re.compile(r"\s*(?:\[[SH]\d+\](?:,\s*)?)+\s*$")
_AUTHOR_RE = re.compile(r"^[A-ZÀ-ÖØ-Ý][\w'\-]+(?:\s+[A-ZÀ-ÖØ-Ý][\w'\-]+){0,2},\s+[A-ZÀ-ÖØ-Ý]")
_APA_YEAR_RE = re.compile(r"\(\s*(?:19|20)\d{2}[a-z]?\s*\)\s*[.,]")


def _core(line: str) -> str:
    text = _MARKER_RE.sub("", _BULLET_RE.sub("", line.strip(), count=1))
    return text.replace("*", "").strip()


def extract_reference_lines(answer: str) -> list[tuple[str, str]]:
    """Baris jawaban yang berbentuk rujukan daftar pustaka: (baris asli, isi tanpa penomoran)."""
    found: list[tuple[str, str]] = []
    for raw in (answer or "").splitlines():
        core = _core(raw)
        if len(core.split()) < 5 or not _YEAR_RE.search(core):
            continue
        if extract_doi(core) or _AUTHOR_RE.match(core) or '"' in core or "“" in core:
            found.append((raw.strip(), core))
        if len(found) >= MAX_REFERENCES:
            break
    return found


def verify_references(answer: str, verifier: CitationVerifier | None = None) -> list[dict[str, Any]]:
    """Memeriksa tiap rujukan pada jawaban ke Crossref atau OpenAlex dan mengembalikan statusnya."""
    lines = extract_reference_lines(answer)
    if not lines:
        return []
    entries = [
        BibliographyEntry(
            raw_text=core, start_char=i, end_char=i + len(core), doi=extract_doi(core),
            year=(m.group(1) if (m := _YEAR_RE.search(core)) else None), title_query=extract_title_query(core),
        )
        for i, (_, core) in enumerate(lines)
    ]
    findings = {f.raw_text: f for f in (verifier or CitationVerifier(timeout_s=4.0, overall_timeout_s=10.0, max_entries=MAX_REFERENCES)).verify_entries(entries)}
    out: list[dict[str, Any]] = []
    for line, core in lines:
        f = findings.get(core)
        out.append({
            "line": line, "text": core, "status": f.status if f else "UNKNOWN",
            "reason": f.reason if f else "Pemeriksaan melewati batas waktu.",
            "url": f.matched_url if f else None, "title": f.matched_title if f else None,
        })
    return out


def remove_reference_line(content: str, line: str) -> str:
    """Menghapus satu baris rujukan dari teks jawaban dan merapikan baris kosong berlebih."""
    kept = [ln for ln in (content or "").splitlines() if ln.strip() != line.strip()]
    return re.sub(r"\n{3,}", "\n\n", "\n".join(kept)).strip()
