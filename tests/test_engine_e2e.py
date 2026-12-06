import json
from pathlib import Path
from unittest.mock import patch

import fitz
import pytest

from rob_toolkit.export import (
    export_framework_as_html,
    export_framework_as_markdown,
    export_robvis_csv,
)
from rob_toolkit.extraction.engine import RoBAssessmentEngine
from rob_toolkit.ingestion.converter import DoclingConverter
from rob_toolkit.r_bridge import find_rscript, generate_robvis_figures


def _create_sample_rct_pdf(path: Path) -> None:
    doc = fitz.open()
    page = doc.new_page()
    page.insert_text(
        (50, 50),
        "Randomized Trial of Drug X vs Placebo (Smith et al., 2024)\n"
        "ClinicalTrials.gov Identifier: NCT01234567\n\n"
        "Methods:\n"
        "This was a parallel-group randomized controlled trial of 120 adults.\n"
        "Participants were allocated 1:1 using a computer-generated random sequence\n"
        "concealed via central pharmacy randomization. Participants and outcome\n"
        "assessors were blinded to group assignment throughout the 12-week trial.\n"
        "An intention-to-treat analysis was performed following a pre-specified\n"
        "statistical analysis plan finalized prior to database lock.\n"
        "Outcome data were available for 118 of 120 (98.3%) randomized participants.\n",
    )
    doc.save(str(path))
    doc.close()


def test_full_pipeline_pdf_to_reports_and_robvis(tmp_path: Path, monkeypatch) -> None:
    pdf_path = tmp_path / "smith_2024.pdf"
    _create_sample_rct_pdf(pdf_path)

    # Redirect output dirs to tmp_path so tests stay isolated
    from config import settings

    monkeypatch.setattr(settings, "MARKDOWN_DIR", tmp_path / "md")
    monkeypatch.setattr(settings, "IMAGES_DIR", tmp_path / "imgs")
    monkeypatch.setattr(settings, "RESULTS_DIR", tmp_path / "results")
    monkeypatch.setattr(settings, "PLOTS_DIR", tmp_path / "plots")

    # Convert PDF (use PyMuPDF fallback directly for fast unit test without loading Docling weights)
    converter = DoclingConverter(pdf_path, use_docling=False)
    md_path = Path(converter.convert())
    assert md_path.exists()
    assert converter.pagemap_path is not None and converter.pagemap_path.exists()

    def fake_query(prompt: str, **kwargs) -> str:
        if "Respond with JSON ONLY:" in prompt and "study_design" in prompt:
            return json.dumps(
                {
                    "study_label": "Smith 2024",
                    "study_design": "randomized_parallel",
                    "design_rationale": "Explicitly states parallel-group randomized controlled trial.",
                    "design_quote": "This was a parallel-group randomized controlled trial of 120 adults.",
                    "nct_number": "NCT01234567",
                    "sample_size": 120,
                    "primary_outcomes": ["Clinical response"],
                }
            )
        # Domain responses with verbatim quotes from the PDF
        if "Domain 1" in prompt:
            return json.dumps(
                {
                    "domain_judgement": "Low",
                    "judgement_rationale": "Adequate randomization and concealment.",
                    "answers": {
                        "1.1": {
                            "response": "Yes",
                            "reasoning": "Computer-generated sequence.",
                            "evidence": ["computer-generated random sequence"],
                            "source_pages": [1],
                        },
                        "1.2": {
                            "response": "Yes",
                            "reasoning": "Central pharmacy concealment.",
                            "evidence": ["concealed via central pharmacy randomization"],
                            "source_pages": [1],
                        },
                        "1.3": {
                            "response": "No",
                            "reasoning": "No baseline imbalance reported.",
                            "evidence": ["No information reported in the manuscript"],
                            "source_pages": [],
                        },
                    },
                }
            )
        if "Domain 2" in prompt:
            return json.dumps(
                {
                    "domain_judgement": "Low",
                    "judgement_rationale": "Blinded and ITT.",
                    "answers": {
                        "2.1": {"response": "No", "reasoning": "Blinded.", "evidence": ["Participants and outcome assessors were blinded to group assignment"]},
                        "2.2": {"response": "No", "reasoning": "Blinded.", "evidence": ["Participants and outcome assessors were blinded to group assignment"]},
                        "2.3": {"response": "Not Applicable", "reasoning": "Blinded.", "evidence": ["No information reported in the manuscript"]},
                        "2.4": {"response": "Not Applicable", "reasoning": "NA", "evidence": ["No information reported in the manuscript"]},
                        "2.5": {"response": "Not Applicable", "reasoning": "NA", "evidence": ["No information reported in the manuscript"]},
                        "2.6": {"response": "Yes", "reasoning": "ITT used.", "evidence": ["An intention-to-treat analysis was performed"]},
                        "2.7": {"response": "Not Applicable", "reasoning": "NA", "evidence": ["No information reported in the manuscript"]},
                    },
                }
            )
        if "Domain 3" in prompt:
            return json.dumps(
                {
                    "domain_judgement": "Low",
                    "judgement_rationale": "98.3% follow-up.",
                    "answers": {
                        "3.1": {"response": "Yes", "reasoning": "98.3% available.", "evidence": ["Outcome data were available for 118 of 120 (98.3%) randomized participants."]},
                        "3.2": {"response": "Not Applicable", "reasoning": "NA", "evidence": ["No information reported in the manuscript"]},
                        "3.3": {"response": "Not Applicable", "reasoning": "NA", "evidence": ["No information reported in the manuscript"]},
                        "3.4": {"response": "Not Applicable", "reasoning": "NA", "evidence": ["No information reported in the manuscript"]},
                    },
                }
            )
        if "Domain 4" in prompt:
            return json.dumps(
                {
                    "domain_judgement": "Low",
                    "judgement_rationale": "Outcome assessors blinded.",
                    "answers": {
                        "4.1": {"response": "No", "reasoning": "Standard outcome.", "evidence": ["No information reported in the manuscript"]},
                        "4.2": {"response": "No", "reasoning": "Same method.", "evidence": ["No information reported in the manuscript"]},
                        "4.3": {"response": "No", "reasoning": "Assessors blinded.", "evidence": ["Participants and outcome assessors were blinded to group assignment"]},
                        "4.4": {"response": "Not Applicable", "reasoning": "NA", "evidence": ["No information reported in the manuscript"]},
                        "4.5": {"response": "Not Applicable", "reasoning": "NA", "evidence": ["No information reported in the manuscript"]},
                    },
                }
            )
        return json.dumps(
            {
                "domain_judgement": "Low",
                "judgement_rationale": "Pre-specified SAP.",
                "answers": {
                    "5.1": {"response": "Yes", "reasoning": "Pre-specified SAP.", "evidence": ["pre-specified statistical analysis plan finalized prior to database lock"]},
                    "5.2": {"response": "No", "reasoning": "Single outcome.", "evidence": ["No information reported in the manuscript"]},
                    "5.3": {"response": "No", "reasoning": "Single analysis.", "evidence": ["No information reported in the manuscript"]},
                },
            }
        )

    with patch("rob_toolkit.extraction.engine.query_model", side_effect=fake_query):
        engine = RoBAssessmentEngine(
            markdown_path=md_path,
            pagemap_path=converter.pagemap_path,
            figure_ocr_path=converter.figure_ocr_path,
        )
        fw, rec = engine.assess(
            manuscript_name=pdf_path.name,
            study_design="auto",
            tool_id="auto",
        )

    assert fw.tool_id == "rob2"
    assert fw.nct_number == "NCT01234567"
    assert fw.judgement == "Low"
    # Verify verbatim quote grounding worked!
    q1_1 = fw.domains[0].questions[0]
    assert q1_1.response is not None
    assert q1_1.response.verified_evidence[0].verification_status == "exact"
    assert q1_1.response.verified_evidence[0].source_page == 1

    # Export reports & robvis CSV
    md_out = tmp_path / "smith_rob.md"
    html_out = tmp_path / "smith_rob.html"
    export_framework_as_markdown(fw, md_out)
    export_framework_as_html(fw, html_out)
    assert "[EXACT]" in md_out.read_text(encoding="utf-8")
    assert "VERIFIED EXACT" in html_out.read_text(encoding="utf-8")

    if find_rscript() is not None:
        csv_path, rtool = export_robvis_csv([fw], tmp_path / "smith_robvis.csv")
        figs = generate_robvis_figures(csv_path, rtool, tmp_path / "r_plots")
        assert figs["traffic_light"] is not None and figs["traffic_light"].exists()
        assert figs["summary"] is not None and figs["summary"].exists()
