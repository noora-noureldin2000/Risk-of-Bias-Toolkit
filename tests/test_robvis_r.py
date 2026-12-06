from pathlib import Path

import pytest

from rob_toolkit.export.robvis_exporter import export_robvis_csv
from rob_toolkit.frameworks.registry import get_framework
from rob_toolkit.r_bridge import find_rscript, generate_robvis_figures
from rob_toolkit.types import ReasonedResponseWithEvidence


def _make_sample_rob2(study_label: str, d1_conceal: str, d5_plan: str):
    fw = get_framework("rob2")
    fw.study_label = study_label
    fw.manuscript = f"{study_label}.pdf"
    answers = {
        "1.1": "Yes",
        "1.2": d1_conceal,
        "1.3": "No",
        "2.1": "No",
        "2.2": "No",
        "2.6": "Yes",
        "3.1": "Yes",
        "4.1": "No",
        "4.2": "No",
        "4.3": "No",
        "5.1": d5_plan,
        "5.2": "No",
        "5.3": "No",
    }
    for d in fw.domains:
        for q in d.questions:
            if q.code in answers:
                q.response = ReasonedResponseWithEvidence(
                    response=answers[q.code],
                    reasoning="Test",
                    evidence=["Quote"],
                )
    return fw


@pytest.mark.skipif(find_rscript() is None, reason="Rscript not installed")
def test_r_robvis_generates_png_plots(tmp_path: Path) -> None:
    fws = [
        _make_sample_rob2("Smith 2022", "Yes", "Yes"),
        _make_sample_rob2("Jones 2023", "No Information", "Yes"),
        _make_sample_rob2("Lee 2024", "No", "No"),
    ]
    csv_path, robvis_tool = export_robvis_csv(fws, tmp_path / "rob2.csv")
    assert robvis_tool == "ROB2"
    figs = generate_robvis_figures(
        csv_path=csv_path,
        robvis_tool=robvis_tool,
        outdir=tmp_path / "plots",
        palette="cochrane",
    )
    assert figs["traffic_light"] is not None and figs["traffic_light"].exists()
    assert figs["summary"] is not None and figs["summary"].exists()
    assert figs["traffic_light"].stat().st_size > 10000
    assert figs["summary"].stat().st_size > 10000


@pytest.mark.skipif(find_rscript() is None, reason="Rscript not installed")
def test_r_robvis_robins_i_and_generic(tmp_path: Path) -> None:
    fw1 = get_framework("robins_i")
    fw1.study_label = "Chen 2023"
    for d in fw1.domains:
        d.explicit_judgement = "Moderate"
    fw1.domains[0].explicit_judgement = "Serious"

    fw2 = get_framework("robins_i")
    fw2.study_label = "Patel 2024"
    for d in fw2.domains:
        d.explicit_judgement = "Low"

    csv_path, robvis_tool = export_robvis_csv([fw1, fw2], tmp_path / "robins_i.csv")
    assert robvis_tool == "ROBINS-I"
    figs = generate_robvis_figures(
        csv_path=csv_path,
        robvis_tool=robvis_tool,
        outdir=tmp_path / "plots_robins",
        palette="colourblind",
    )
    assert figs["traffic_light"] is not None and figs["traffic_light"].exists()
    assert figs["summary"] is not None and figs["summary"].exists()

    # Generic (e.g. NOS Cohort)
    n1 = get_framework("nos_cohort")
    n1.study_label = "Alvarez 2021"
    for d in n1.domains:
        d.explicit_judgement = "Low"
    n2 = get_framework("nos_cohort")
    n2.study_label = "Kim 2022"
    for d in n2.domains:
        d.explicit_judgement = "Some concerns"

    ncsv, ntool = export_robvis_csv([n1, n2], tmp_path / "nos.csv")
    assert ntool == "Generic"
    nfigs = generate_robvis_figures(
        csv_path=ncsv,
        robvis_tool=ntool,
        outdir=tmp_path / "plots_nos",
        palette="cochrane",
    )
    assert nfigs["traffic_light"] is not None and nfigs["traffic_light"].exists()
    assert nfigs["summary"] is not None and nfigs["summary"].exists()
