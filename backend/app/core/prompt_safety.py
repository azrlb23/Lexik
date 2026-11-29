from __future__ import annotations

import re

PROMPT_TAGS = ("untrusted_manuscript", "riwayat_percakapan", "pertanyaan_pengguna", "naskah_asal")
_TAG_RE = re.compile(r"<\s*/?\s*(?:" + "|".join(PROMPT_TAGS) + r")\s*/?\s*>", re.IGNORECASE)


def neutralize_delimiters(text: str | None) -> str:
    """Membuang penanda pembatas prompt dari teks tak tepercaya agar tidak bisa menutup blok datanya."""
    return _TAG_RE.sub("", text or "")


def wrap_untrusted(tag: str, text: str | None) -> str:
    """Membungkus teks tak tepercaya dalam tag pembatas setelah penanda di dalamnya dinetralkan."""
    return f"<{tag}>\n{neutralize_delimiters(text)}\n</{tag}>"
