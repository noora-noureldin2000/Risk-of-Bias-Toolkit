from pathlib import Path

from rob_toolkit.frameworks.registry import get_framework
from rob_toolkit.types import Framework, ReasonedResponseWithEvidence


def _answer_all(fw: Framework, answers_by_code: dict[str, str]) -> Framework:
    for d in fw.domains:
        for q in d.questions:
            if q.code in answers_by_code:
                q.response = ReasonedResponseWithEvidence(
                    response=answers_by_code[q.code],
                    reasoning="Test reasoning",
                    evidence=["Test verbatim quote"],
                )
    return fw


def test_rob2_low_risk_all_domains() -> None:
    fw = get_framework("rob2")
    _answer_all(
        fw,
        {
            "1.1": "Yes",
            "1.2": "Yes",
            "1.3": "No",
            "2.1": "No",
            "2.2": "No",
            "2.3": "Not Applicable",
            "2.4": "Not Applicable",
            "2.5": "Not Applicable",
            "2.6": "Yes",
            "2.7": "Not Applicable",
            "3.1": "Yes",
            "3.2": "Not Applicable",
            "3.3": "Not Applicable",
            "3.4": "Not Applicable",
            "4.1": "No",
            "4.2": "No",
            "4.3": "No",
            "4.4": "Not Applicable",
            "4.5": "Not Applicable",
            "5.1": "Yes",
            "5.2": "No",
            "5.3": "No",
        },
    )
    assert [d.judgement for d in fw.domains] == ["Low", "Low", "Low", "Low", "Low"]
    assert fw.judgement == "Low"


def test_rob2_high_risk_unconcealed_and_json_roundtrip(tmp_path: Path) -> None:
    fw = get_framework("rob2")
    _answer_all(
        fw,
        {
            "1.1": "Yes",
            "1.2": "No",  # triggers High in D1
            "1.3": "No",
            "2.1": "No",
            "2.2": "No",
            "2.6": "Yes",
            "3.1": "Yes",
            "4.1": "No",
            "4.2": "No",
            "4.3": "No",
            "5.1": "Yes",
            "5.2": "No",
            "5.3": "No",
        },
    )
    assert fw.domains[0].judgement == "High"
    assert fw.judgement == "High"

    out = tmp_path / "rob2_test.json"
    fw.save(out)
    loaded = Framework.load(out)
    assert loaded.domains[0].judgement == "High"
    assert loaded.judgement == "High"


def test_nos_cohort_star_scoring() -> None:
    fw = get_framework("nos_cohort")
    _answer_all(
        fw,
        {
            "S1": "1 star (Low risk)",
            "S2": "1 star (Low risk)",
            "S3": "1 star (Low risk)",
            "S4": "1 star (Low risk)",
            "C1": "2 stars (Controls most important + additional factor)",
            "O1": "1 star (Low risk)",
            "O2": "1 star (Low risk)",
            "O3": "0 stars (High risk)",
        },
    )
    assert fw.judgement == "Low"
    assert fw.metadata["nos_total_stars"] == 8
    assert "Good quality" in fw.metadata["ahrq_quality"]


def test_amstar2_critical_flaw_confidence() -> None:
    fw = get_framework("amstar_2")
    answers = {q.code: "Yes" for d in fw.domains for q in d.questions}
    answers["2"] = "No"  # 1 critical flaw -> Low confidence
    _answer_all(fw, answers)
    assert fw.judgement == "High"
    assert fw.metadata["amstar2_confidence"] == "Low"

    answers["4"] = "No"  # 2 critical flaws -> Critically low
    _answer_all(fw, answers)
    assert fw.judgement == "Critical"
    assert fw.metadata["amstar2_confidence"] == "Critically low"


def test_rob1_and_quadas3_load() -> None:
    rob1 = get_framework("rob1")
    assert len(rob1.domains) == 7
    q3 = get_framework("quadas_3")
    assert len(q3.domains) == 4
    assert sum(len(d.questions) for d in q3.domains) == 20
