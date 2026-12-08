from __future__ import annotations

import re
from urllib.parse import urlparse

from app.engine.preprocessor import TextPreprocessor
from app.engine.tier1_filters import content_words

NOISE_DOMAINS: frozenset[str] = frozenset({
    "instagram.com",
    "tiktok.com",
    "facebook.com",
    "fb.com",
    "twitter.com",
    "x.com",
    "linkedin.com",
    "pinterest.com",
    "threads.net",
    "youtube.com",
    "youtu.be",
    "circuitverse.org",
})

_HASHTAG_RE = re.compile(r"#\w+")
_UI_NOISE_RE = re.compile(r"\b\d+\s+(?:Stars?|Views?|Likes?|Followers?)\b", re.IGNORECASE)


def is_noise_url(url: str) -> bool:
    """Mengembalikan True jika URL kosong atau berasal dari domain media sosial/noise."""
    cleaned = (url or "").strip()
    if not cleaned:
        return True
    host = (urlparse(cleaned).hostname or "").lower().rstrip(".")
    if not host:
        return False
    return any(host == domain or host.endswith(f".{domain}") for domain in NOISE_DOMAINS)


def _truncate_at_word(text: str, max_len: int) -> str:
    if max_len <= 0:
        return ""
    if len(text) <= max_len:
        return text
    sliced = text[: max_len + 1]
    if " " in sliced:
        cut = sliced.rsplit(" ", 1)[0].strip()
        if cut:
            return cut
    return text[:max_len].strip()


def clean_source_title(title: str, max_len: int = 140) -> str:
    """Menormalisasi spasi judul sumber web dan memotong rapi pada batas kata."""
    cleaned = " ".join((title or "").split())
    if not cleaned:
        return "Sumber Web Publik"
    return _truncate_at_word(cleaned, max_len)


def clean_snippet(snippet: str, max_len: int = 450) -> str:
    """Membersihkan tagar dan penghitung UI dari cuplikan web serta memotong rapi."""
    text = _HASHTAG_RE.sub(" ", snippet or "")
    text = _UI_NOISE_RE.sub(" ", text)
    cleaned = " ".join(text.split())
    if not cleaned:
        return ""
    return _truncate_at_word(cleaned, max_len)


def build_smart_query(text: str, max_terms: int = 8) -> str:
    """Menyusun kueri pencarian dari kata bermakna dengan irisan tengah untuk kalimat panjang."""
    terms = content_words(text)
    if len(terms) < 3:
        terms = [w for w in TextPreprocessor.tokenize_words(text) if len(w) > 3]
    if len(terms) > max_terms + 4:
        start = (len(terms) - max_terms) // 2
        selected = terms[start : start + max_terms]
    else:
        selected = terms[:max_terms]
    return " ".join(selected)
