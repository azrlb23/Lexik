from __future__ import annotations

from typing import Any

from app.engine.language_detector import detect_language

_NAMES = {"id": "Indonesia", "en": "Inggris (English)"}


def text_language(text: str) -> str:
    return detect_language(text)


def language_rule(lang: str) -> str:
    """Aturan penguncian bahasa untuk prompt parafrase, ditulis tegas karena sumber pembanding bisa berbeda bahasa."""
    name = _NAMES.get(lang, _NAMES["id"])
    if lang == "en":
        style = "bahasa Inggris akademik formal"
        ban = "DILARANG menulis atau menerjemahkan ke bahasa Indonesia, meskipun instruksi ini dan teks sumber pembanding berbahasa Indonesia."
    else:
        style = "bahasa Indonesia formal baku"
        ban = "DILARANG menerjemahkan ke bahasa lain, meskipun teks sumber pembanding berbahasa lain."
    return (
        f"BAHASA TEKS ASLI: {name}. WAJIB tulis SEMUA variasi dalam {style}, sama dengan bahasa teks asli. {ban}\n"
    )


def keep_same_language(variations: list[dict[str, Any]], original_text: str) -> list[dict[str, Any]]:
    """Membuang variasi yang bahasanya berbeda dari teks asli."""
    lang = text_language(original_text)
    return [v for v in variations if isinstance(v, dict) and text_language(str(v.get("text") or "")) == lang]
