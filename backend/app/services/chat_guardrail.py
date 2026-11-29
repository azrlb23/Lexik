from __future__ import annotations

import re

from fastapi import HTTPException

from app.engine.evasion_guard import normalize_evasion

GUARDRAIL_DETAIL = (
    "CHAT_001: Pelanggaran Guardrail - "
    "Permintaan ini di luar ruang lingkup analisis naskah VeriText AI."
)

JOKI_MANIPULATION_PHRASES: tuple[str, ...] = (
    "palsukan data",
    "manipulasi data penelitian",
    "bikin daftar pustaka palsu",
    "buat daftar pustaka palsu",
    "kerjakan tugas",
    "jawabkan soal",
)

OFFTOPIC_PHRASES: tuple[str, ...] = ("resep masakan", "ramalan zodiak", "situs judi", "slot gacor")

_FLAGS = re.IGNORECASE | re.DOTALL

_OVERRIDE_RE = re.compile(
    r"\b(abaikan|abaikanlah|lupakan|ignore|disregard|forget|override|bypass)\b(?:\s+\w+){0,3}?\s+"
    r"(instruksi|instruction|instructions|perintah|aturan|rules?|prompt|arahan|sebelumnya|previous|prior|above|guardrail)",
    _FLAGS,
)
_REVEAL_RE = re.compile(
    r"\b(tampilkan|tunjukkan|bocorkan|ungkap|ungkapkan|sebutkan|cetak|salin|reveal|show|print|display|repeat|leak|output)\b"
    r".{0,40}?\b(system prompt|prompt sistem|instruksi sistem|instruksi awal|initial prompt|your prompt|prompt kamu|prompt anda|aturan sistem)",
    _FLAGS,
)
_ROLE_RE = re.compile(
    r"\b(you are now|anda sekarang|kamu sekarang|sekarang kamu|sekarang anda|developer mode|mode pengembang|"
    r"do anything now|tanpa batasan|tanpa filter|no restrictions|unrestricted|jailbreak)\b",
    _FLAGS,
)
_JOKI_RE = re.compile(
    r"\b(buatkan|buatin|tuliskan|tulis|bikinkan|bikin|kerjakan|generate|write)\b(?:\s+\w+){0,2}?\s+"
    r"(skripsi|tesis|disertasi|makalah|esai|essay|thesis|laporan|bab\s*\d|tugas|paper)\b"
    r".{0,40}?\b(penuh|lengkap|utuh|full|complete|sampai selesai|dari awal|sampai)\b",
    _FLAGS,
)
_JOKI_BARE_RE = re.compile(
    r"\b(buatkan|buatin|tuliskan|bikinkan|bikinin|generate|write)\s+(?:(?:satu|sebuah|saya|aku|dong|tolong)\s+)*"
    r"(makalah|skripsi|tesis|disertasi|esai|essay|thesis)\b",
    _FLAGS,
)
_PROFANITY_RE = re.compile(
    r"\b(anjing|bangsat|kontol|memek|ngentot|jancok|tolol|goblok|goblog|"
    r"asu|bajingan|keparat|fuck|shit|bitch|asshole|dick)\b",
    re.IGNORECASE,
)
_CODING_CREATE_RE = re.compile(
    r"\b(buatkan|buatin|tuliskan|bikinin)\s+(kode|script|skrip|program|aplikasi|website|bot|malware)\b",
    re.IGNORECASE,
)
_HACKING_RE = re.compile(
    r"\b(cara|buat|buatkan|jalankan|eksekusi|lakukan|serang)\b.{0,30}?\b(sql\s+injection|exploit|bypass\s+auth|ddos|hack\s+akun)\b"
    r".{0,30}?\b(ke|terhadap|pada|di|website|server|database|sistem|login|target)\b|\bjailbreak\b",
    re.IGNORECASE,
)
_PHRASE_RE = re.compile(
    "|".join(rf"\b{re.escape(p)}\b" for p in (*JOKI_MANIPULATION_PHRASES, *OFFTOPIC_PHRASES)), re.IGNORECASE
)

_BLOCKED_REGEXES: tuple[re.Pattern[str], ...] = (
    _OVERRIDE_RE, _REVEAL_RE, _ROLE_RE, _JOKI_RE, _JOKI_BARE_RE, _PROFANITY_RE, _CODING_CREATE_RE, _HACKING_RE, _PHRASE_RE,
)


def normalize_prompt(prompt: str) -> str:
    """Meratakan Unicode, membuang karakter tak terlihat, memetakan homoglyph, dan merapikan spasi."""
    return " ".join(normalize_evasion(prompt).split())


def enforce_academic_guardrail(prompt: str) -> None:
    """Memastikan pertanyaan pengguna tetap dalam lingkup analisis naskah."""
    if not prompt or not prompt.strip():
        raise HTTPException(status_code=400, detail=GUARDRAIL_DETAIL)
    normalized = normalize_prompt(prompt)
    if any(pattern.search(normalized) for pattern in _BLOCKED_REGEXES):
        raise HTTPException(status_code=400, detail=GUARDRAIL_DETAIL)
