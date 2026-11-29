from __future__ import annotations

import re
from typing import Any

MAX_REFERENCED = 5
_KEY_RE = re.compile(r"\[?\b([SH])\s?(\d{1,3})\b\]?", re.IGNORECASE)
_NUMBER_RE = re.compile(r"\b(?:nomor|no\.?|sorotan|bagian|item|butir|kalimat)\s+(?:ke-?\s*)?(\d{1,3})\b", re.IGNORECASE)


def resolve_followup(question: str, citations: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Kutipan pada jawaban sebelumnya yang dirujuk pengguna ("jelaskan H3", "nomor 5", "[S2]"), maksimal lima."""
    if not citations or not question:
        return []
    by_key = {str(c.get("key", "")).upper(): c for c in citations}
    wanted: list[str] = [f"{m.group(1).upper()}{int(m.group(2))}" for m in _KEY_RE.finditer(question)]
    prefix = "H" if any(k.startswith("H") for k in by_key) else "S"
    wanted += [f"{prefix}{int(m.group(1))}" for m in _NUMBER_RE.finditer(question)]
    picked: list[dict[str, Any]] = []
    for key in wanted:
        if key in by_key and by_key[key] not in picked:
            picked.append(by_key[key])
    return picked[:MAX_REFERENCED]


def followup_context(picked: list[dict[str, Any]]) -> str:
    """Blok konteks untuk kalimat yang dirujuk pengguna, agar jawaban tertuju tepat pada kalimat itu."""
    if not picked:
        return ""
    lines = [f'- {c["key"]} (naskah "{c.get("document_title") or "-"}"): "{c.get("excerpt", "")}"' for c in picked]
    return "Kalimat yang dirujuk pengguna dari jawaban sebelumnya:\n" + "\n".join(lines)
