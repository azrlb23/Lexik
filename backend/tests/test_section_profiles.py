"""Pengujian unit untuk profil aturan dan pesan penolakan bagian dokumen."""
from __future__ import annotations

import re

from app.engine.section_types import REFUSED, SectionType
from app.services.section_profiles import PROFILES, SectionProfile, profile_for

_EMOJI_RE = re.compile(
    "["
    "\U0001F300-\U0001F9FF"
    "\U0001FA00-\U0001FAFF"
    "\u2600-\u26FF"
    "\u2700-\u27BF"
    "]+"
)


def test_profiles_cover_every_section_type() -> None:
    assert set(PROFILES.keys()) == set(SectionType)


def test_refused_sections_have_non_empty_messages_and_empty_rules() -> None:
    for sec_type in REFUSED:
        prof = profile_for(sec_type)
        assert isinstance(prof, SectionProfile)
        assert prof.rules == ""
        assert prof.refuse_message is not None
        assert len(prof.refuse_message.strip()) > 0


def test_tabel_isi_contains_required_refuse_phrase() -> None:
    prof = profile_for(SectionType.TABEL_ISI)
    assert prof.refuse_message is not None
    assert "Isi tabel belum dapat diubah" in prof.refuse_message


def test_non_refused_sections_have_rules_and_no_refuse_message() -> None:
    allowed = set(SectionType) - REFUSED
    assert len(allowed) == 10
    for sec_type in allowed:
        prof = profile_for(sec_type)
        assert prof.refuse_message is None
        assert len(prof.rules.strip()) > 0


def test_abstrak_rules_include_required_keywords() -> None:
    prof = profile_for(SectionType.ABSTRAK)
    lowered = prof.rules.lower()
    assert "tanpa menambah fakta" in lowered
    assert "urutan" in lowered


def test_profiles_contain_zero_emoji() -> None:
    for prof in PROFILES.values():
        assert not _EMOJI_RE.search(prof.name)
        assert not _EMOJI_RE.search(prof.rules)
        if prof.refuse_message:
            assert not _EMOJI_RE.search(prof.refuse_message)


def test_profile_for_fallback_on_unknown_value() -> None:
    assert profile_for("TIDAK_ADA") == PROFILES[SectionType.UMUM]  # type: ignore[arg-type]
