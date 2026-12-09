from app.engine.bibliography_parser import find_bibliography_section
from app.engine.preprocessor import TextPreprocessor
from app.engine.scoring_policy import compute_similarity_score, evaluate_verdict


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
