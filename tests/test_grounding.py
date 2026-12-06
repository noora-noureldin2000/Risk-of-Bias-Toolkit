from rob_toolkit.extraction.grounding import verify_quote


def test_verify_quote_exact_with_pdf_hyphenation() -> None:
    corpus = (
        "Participants were randomized using a computer-\ngenerated random sequence "
        "concealed in sequentially numbered, opaque, sealed envelopes."
    )
    pages = [{"page": 3, "text": corpus}]
    res = verify_quote(
        "computer-generated random sequence concealed in sequentially numbered, opaque, sealed envelopes",
        corpus,
        pages,
    )
    assert res.verification_status == "exact"
    assert res.match_score == 1.0
    assert res.source_page == 3


def test_verify_quote_unverified_hallucination() -> None:
    corpus = "This observational cohort followed 200 patients for 5 years."
    res = verify_quote(
        "Double-blind placebo-controlled randomization was carried out by pharmacy",
        corpus,
    )
    assert res.verification_status == "unverified"


def test_verify_quote_no_information_sentinel() -> None:
    res = verify_quote("No information reported in the manuscript", "Some text")
    assert res.verification_status == "not_applicable"
