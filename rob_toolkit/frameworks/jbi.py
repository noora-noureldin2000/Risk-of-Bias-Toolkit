from rob_toolkit.types import Domain, Framework, Question

JBI_ANSWERS = ["Yes", "No", "Unclear", "Not Applicable"]


def _jbi_item_judgement(domain: Domain) -> str | None:
    ans = domain.questions[0].effective_answer if domain.questions else None
    if ans is None:
        return None
    if ans == "Yes":
        return "Low"
    if ans == "No":
        return "High"
    if ans == "Not Applicable":
        return "Not applicable"
    return "Some concerns"


def _jbi_overall(framework: Framework) -> str | None:
    judgements = [d.judgement for d in framework.domains]
    if not judgements or any(j is None for j in judgements):
        return None
    if any(j == "High" for j in judgements):
        return "High"
    if any(j == "Some concerns" for j in judgements):
        return "Some concerns"
    return "Low"


def _build_jbi(
    tool_id: str,
    name: str,
    study_design: str,
    items: list[tuple[str, str]],
) -> Framework:
    domains = []
    for idx, (short, question_text) in enumerate(items, start=1):
        domains.append(
            Domain(
                index=idx,
                short_name=f"Q{idx}",
                name=short,
                judgement_function=_jbi_item_judgement,
                questions=[
                    Question(
                        code=f"JBI.{idx}",
                        index=float(idx),
                        question=f"Q{idx}: {question_text}",
                        allowed_answers=JBI_ANSWERS,
                    )
                ],
            )
        )
    return Framework(
        tool_id=tool_id,
        name=name,
        version="JBI Critical Appraisal Tools",
        robvis_tool="Generic",
        study_design=study_design,
        citation="Aromataris E, Lockwood C, Porritt K, Pilla B, Jordan Z (eds). JBI Manual for Evidence Synthesis. JBI, 2024.",
        overall_judgement_function=_jbi_overall,
        domains=domains,
    )


def get_jbi_quasi_experimental_framework() -> Framework:
    return _build_jbi(
        tool_id="jbi_quasi_experimental",
        name="JBI Critical Appraisal Checklist — Quasi-Experimental Studies",
        study_design="Quasi-Experimental / Before-After Study",
        items=[
            ("Cause and effect clear", "Is it clear in the study what is the 'cause' and what is the 'effect' (temporal precedence)?"),
            ("Comparable participants", "Were the participants included in any comparisons similar?"),
            ("Similar treatment/care", "Were the participants included in any comparisons receiving similar treatment/care, other than the exposure/intervention of interest?"),
            ("Control group", "Was there a control group?"),
            ("Multiple measurements", "Were there multiple measurements of the outcome both pre and post the intervention/exposure?"),
            ("Follow-up complete", "Was follow up complete and if not, were differences between groups in terms of their follow up adequately described and analyzed?"),
            ("Same outcome measurement", "Were the outcomes of participants included in any comparisons measured in the same way?"),
            ("Reliable outcome measurement", "Were outcomes measured in a reliable way?"),
            ("Appropriate statistical analysis", "Was appropriate statistical analysis used?"),
        ],
    )


def get_jbi_cross_sectional_framework() -> Framework:
    return _build_jbi(
        tool_id="jbi_cross_sectional",
        name="JBI Critical Appraisal Checklist — Analytical Cross-Sectional Studies",
        study_design="Analytical Cross-Sectional Study",
        items=[
            ("Inclusion criteria defined", "Were the criteria for inclusion in the sample clearly defined?"),
            ("Subjects & setting described", "Were the study subjects and the setting described in detail?"),
            ("Valid exposure measurement", "Was the exposure measured in a valid and reliable way?"),
            ("Objective condition criteria", "Were objective, standard criteria used for measurement of the condition?"),
            ("Confounding identified", "Were confounding factors identified?"),
            ("Confounding strategies", "Were strategies to deal with confounding factors stated?"),
            ("Valid outcome measurement", "Were the outcomes measured in a valid and reliable way?"),
            ("Appropriate statistical analysis", "Was appropriate statistical analysis used?"),
        ],
    )


def get_jbi_qualitative_framework() -> Framework:
    return _build_jbi(
        tool_id="jbi_qualitative",
        name="JBI Critical Appraisal Checklist — Qualitative Research",
        study_design="Qualitative Research Study",
        items=[
            ("Philosophical & methodology congruity", "Is there congruity between the stated philosophical perspective and the research methodology?"),
            ("Methodology & question congruity", "Is there congruity between the research methodology and the research question or objectives?"),
            ("Methodology & data collection", "Is there congruity between the research methodology and the methods used to collect data?"),
            ("Methodology & analysis", "Is there congruity between the research methodology and the representation and analysis of data?"),
            ("Methodology & interpretation", "Is there congruity between the research methodology and the interpretation of results?"),
            ("Researcher cultural/theoretical location", "Is there a statement locating the researcher culturally or theoretically?"),
            ("Researcher influence addressed", "Is the influence of the researcher on the research, and vice-versa, addressed?"),
            ("Participant voices represented", "Are participants, and their voices, adequately represented?"),
            ("Ethical approval", "Is the research ethical according to current criteria / evidence of ethical approval by an appropriate body?"),
            ("Conclusions flow from analysis", "Do the conclusions drawn in the research report flow from the analysis, or interpretation, of the data?"),
        ],
    )
