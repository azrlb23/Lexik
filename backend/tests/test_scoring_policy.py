from app.engine.bibliography_parser import find_bibliography_section
from app.engine.preprocessor import TextPreprocessor
from app.engine.scoring_policy import compute_similarity_score, evaluate_verdict
from app.models.audit import AuditReport, AuditSentence
from app.services.pdf_certificate_draw import certificate_verdict
from app.services.pdf_certificate_service import generate_pdf_certificate
from app.services.pdf_certificate_template import build_matched_sources_table
import uuid


def test_compute_similarity_score_union_and_bounds():
    assert compute_similarity_score(100.0, 0.0) == 100.0
    assert compute_similarity_score(0.0, 100.0) == 85.0
    assert compute_similarity_score(9.8, 14.8) == 22.38
    assert compute_similarity_score(80.0, 40.0) == 100.0
    assert compute_similarity_score(float("nan"), 50.0) == 42.5
    assert compute_similarity_score(float("inf"), 20.0) == 17.0


def test_evaluate_verdict_hard_triggers():
    assert evaluate_verdict(
        11.7,
        matched_sources=[{"title": "Jurnal A", "contribution_pct": 9.2}],
    ) == ("Perlu Tinjauan Lanjutan", "#B45309")

    assert evaluate_verdict(
        18.0,
        matched_sources=[{"title": "Jurnal A", "contribution_pct": 22.0}],
    ) == ("Memerlukan Revisi", "#B91C1C")

    verbatim_t1 = [
        {"tier": "T1", "color": "RED", "similarity": 1.0, "source_title": "Jurnal A"}
        for _ in range(5)
    ]
    assert evaluate_verdict(10.0, heatmap_annotations=verbatim_t1) == (
        "Perlu Tinjauan Lanjutan",
        "#B45309",
    )

    resolved = [
        {
            "tier": "T1",
            "color": "RESOLVED_GREEN",
            "similarity": 1.0,
            "source_title": "Jurnal A",
        }
        for _ in range(5)
    ]
    assert evaluate_verdict(10.0, heatmap_annotations=resolved) == (
        "Memenuhi Standar Orisinalitas",
        "#047857",
    )

    assert evaluate_verdict(
        12.0,
        matched_sources=[{"title": "Jurnal A", "contribution_pct": 2.5}],
    ) == ("Memenuhi Standar Orisinalitas", "#047857")


def test_preprocessor_marks_bibliography_as_citation_preserving_section():
    text = (
        "Konsumsi kopi generasi Z meningkat pesat di kota besar. "
        "Penelitian ini dilakukan di Palembang.\n\n"
        "DAFTAR PUSTAKA\n\n"
        "Budiman, S. (2021). Pengaruh suasana kafe terhadap keputusan pembelian. "
        "Jurnal Manajemen, 8(4), 483-490."
    )
    bib = find_bibliography_section(text)
    assert bib is not None

    spans = TextPreprocessor.segment_sentences(text)
    heading_pos = text.index("DAFTAR PUSTAKA")
    body_spans = [s for s in spans if s.start_char < heading_pos]
    bib_spans = [s for s in spans if s.start_char >= bib[0]]

    assert len(body_spans) == 2
    assert all(s.is_citation is False for s in body_spans)
    assert len(bib_spans) >= 1
    assert all(s.is_citation is True for s in bib_spans)


def test_matched_sources_table_preserves_fractional_contribution_pct():
    table = build_matched_sources_table(
        [{"title": "Sumber A", "contribution_pct": 0.7, "tier": "T1"}],
        None,
        None,
    )
    pct_text = table._cellvalues[1][2].text
    assert "0.7%" in pct_text
    assert "70.0%" not in pct_text


def test_pdf_certificate_verdict_uses_hard_trigger():
    verdict, tone = certificate_verdict(
        11.7,
        matched_sources=[{"title": "Jurnal A", "contribution_pct": 9.2, "tier": "T1"}],
    )
    assert verdict == "Perlu Tinjauan Lanjutan"
    assert tone == "#B45309"
    pdf_bytes = generate_pdf_certificate(
        "rep-1", "uuid-1", "doc.pdf", "Azriel", "2026-12-10",
        11.7, 9.8, 14.8, 11.0,
        matched_sources=[{"title": "Jurnal A", "contribution_pct": 9.2, "tier": "T1"}],
    )
    assert pdf_bytes.startswith(b"%PDF")


def test_paraphrase_legacy_report_does_not_increase_composite_score():
    from app.services.assistant_service import AssistantService

    s1 = AuditSentence(
        id=uuid.uuid4(), sentence_index=0, sentence_text="Old text.",
        current_text="Old text.", match_type="RED", similarity_score=80.0,
        start_char=0, end_char=9,
    )
    s2 = AuditSentence(
        id=uuid.uuid4(), sentence_index=1, sentence_text="Second sentence.",
        current_text="Second sentence.", match_type="ORANGE", similarity_score=70.0,
        start_char=10, end_char=26,
    )
    report = AuditReport(
        score_lexical=9.8, score_semantic=14.8, score_stylometric=11.0,
        score_composite=11.7,
        heatmap_annotations=[
            {"start": 0, "end": 9, "color": "RED", "similarity": 80.0, "text_snippet": "Old text."},
            {"start": 10, "end": 26, "color": "ORANGE", "similarity": 70.0, "text_snippet": "Second sentence."},
        ],
    )
    res = AssistantService.apply_paraphrase_in_place(
        s1, "Kalimat baru sepenuhnya berbeda.", [s1, s2], report
    )
    assert report.score_composite <= 11.7
    assert res["new_composite_score"] <= 11.7
