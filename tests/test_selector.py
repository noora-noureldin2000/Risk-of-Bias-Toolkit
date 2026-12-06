import pytest

from rob_toolkit.selector import pick_tool_for_design


@pytest.mark.parametrize(
    "design,expected_tool",
    [
        ("RCT", "rob2"),
        ("randomized controlled trial", "rob2"),
        ("cluster randomized trial", "rob2_cluster"),
        ("stepped-wedge cluster trial", "rob2_cluster"),
        ("randomized crossover trial", "rob2_crossover"),
        ("non-randomized intervention study", "robins_i"),
        ("NRSI", "robins_i"),
        ("quasi-experimental", "jbi_quasi_experimental"),
        ("environmental exposure cohort", "robins_e"),
        ("observational cohort", "nos_cohort"),
        ("case-control study", "nos_case_control"),
        ("cross-sectional study", "nos_cross_sectional"),
        ("diagnostic accuracy study", "quadas_3"),
        ("prognostic factor study", "quips"),
        ("systematic review", "amstar_2"),
        ("qualitative research", "jbi_qualitative"),
    ],
)
def test_pick_tool_for_design(design: str, expected_tool: str) -> None:
    rec, fw = pick_tool_for_design(design)
    assert fw.tool_id == expected_tool
    assert rec.recommended_tool_id == expected_tool


def test_explicit_tool_override() -> None:
    rec, fw = pick_tool_for_design("diagnostic accuracy", prefer_tool="quadas-2")
    assert fw.tool_id == "quadas_2"
    assert fw.robvis_tool == "QUADAS-2"


def test_unknown_design_raises() -> None:
    with pytest.raises(ValueError):
        pick_tool_for_design("astrology chart")
