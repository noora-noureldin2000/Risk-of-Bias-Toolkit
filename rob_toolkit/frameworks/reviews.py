from rob_toolkit.types import Domain, Framework, Question

AMSTAR_ANSWERS = ["Yes", "Partial Yes", "No", "No meta-analysis conducted"]
ROBIS_ANSWERS = ["Yes", "Probably Yes", "Probably No", "No", "No Information"]


def _amstar_domain_judgement(domain: Domain) -> str | None:
    answers = [q.effective_answer for q in domain.questions]
    if any(a is None for a in answers):
        return None
    has_critical_no = any(
        q.is_critical and q.effective_answer == "No" for q in domain.questions
    )
    if has_critical_no:
        return "High"
    if any(q.effective_answer in {"No", "Partial Yes"} for q in domain.questions):
        return "Some concerns"
    return "Low"


def amstar2_overall(framework: Framework) -> str | None:
    """AMSTAR 2 confidence rating mapped to robvis-compatible labels + confidence note."""
    all_q = [q for d in framework.domains for q in d.questions]
    if not all_q or any(q.effective_answer is None for q in all_q):
        return None
    critical_flaws = sum(
        1 for q in all_q if q.is_critical and q.effective_answer == "No"
    )
    non_critical_flaws = sum(
        1 for q in all_q if not q.is_critical and q.effective_answer == "No"
    )
    if critical_flaws > 1:
        framework.metadata["amstar2_confidence"] = "Critically low"
        return "Critical"
    if critical_flaws == 1:
        framework.metadata["amstar2_confidence"] = "Low"
        return "High"
    if non_critical_flaws > 1:
        framework.metadata["amstar2_confidence"] = "Moderate"
        return "Some concerns"
    framework.metadata["amstar2_confidence"] = "High"
    return "Low"


def get_amstar2_framework() -> Framework:
    """AMSTAR 2: 16-item critical appraisal tool for systematic reviews (7 critical domains)."""
    items = [
        (1, "1", "PICO components in research questions and inclusion criteria?", False, ["Yes", "No"]),
        (1, "2", "Explicit statement of a priori review methods/protocol and justification of deviations? [CRITICAL]", True, ["Yes", "Partial Yes", "No"]),
        (1, "3", "Explanation of selection of study designs for inclusion?", False, ["Yes", "No"]),
        (2, "4", "Comprehensive literature search strategy? [CRITICAL]", True, ["Yes", "Partial Yes", "No"]),
        (2, "5", "Study selection performed in duplicate?", False, ["Yes", "No"]),
        (2, "6", "Data extraction performed in duplicate?", False, ["Yes", "No"]),
        (2, "7", "List of excluded studies and justification of exclusions? [CRITICAL]", True, ["Yes", "Partial Yes", "No"]),
        (2, "8", "Included studies described in adequate detail?", False, ["Yes", "Partial Yes", "No"]),
        (3, "9", "Satisfactory technique for assessing risk of bias (RoB) in included studies? [CRITICAL]", True, ["Yes", "Partial Yes", "No"]),
        (3, "10", "Sources of funding reported for included studies?", False, ["Yes", "No"]),
        (4, "11", "Appropriate methods for statistical combination of results in meta-analysis? [CRITICAL]", True, ["Yes", "No", "No meta-analysis conducted"]),
        (4, "12", "Assessed potential impact of RoB in individual studies on meta-analysis results?", False, ["Yes", "No", "No meta-analysis conducted"]),
        (4, "13", "Accounted for RoB in individual studies when interpreting/discussing review results? [CRITICAL]", True, ["Yes", "No"]),
        (4, "14", "Satisfactory explanation for, and discussion of, heterogeneity?", False, ["Yes", "No"]),
        (4, "15", "Adequate investigation and discussion of publication bias (small-study bias)? [CRITICAL]", True, ["Yes", "No", "No meta-analysis conducted"]),
        (4, "16", "Reported any potential conflicts of interest and review funding?", False, ["Yes", "No"]),
    ]

    domain_meta = {
        1: ("D1", "Protocol & Eligibility (AMSTAR 2 Items 1-3)"),
        2: ("D2", "Search, Selection & Data (AMSTAR 2 Items 4-8)"),
        3: ("D3", "RoB Appraisal & Funding (AMSTAR 2 Items 9-10)"),
        4: ("D4", "Synthesis, Heterogeneity & Reporting (AMSTAR 2 Items 11-16)"),
    }

    domains_map: dict[int, Domain] = {
        idx: Domain(
            index=idx,
            short_name=short,
            name=name,
            judgement_function=_amstar_domain_judgement,
            questions=[],
        )
        for idx, (short, name) in domain_meta.items()
    }

    for dom_idx, code, text, critical, allowed in items:
        domains_map[dom_idx].questions.append(
            Question(
                code=code,
                index=float(code),
                question=f"Item {code}: {text}",
                allowed_answers=allowed,
                is_critical=critical,
            )
        )

    return Framework(
        tool_id="amstar_2",
        name="AMSTAR 2 (Appraisal of Systematic Reviews)",
        version="2017",
        robvis_tool="Generic",
        study_design="Systematic Review / Meta-Analysis",
        citation="Shea BJ, Reeves BC, Wells G, et al. AMSTAR 2: a critical appraisal tool for systematic reviews that include randomised or non-randomised studies of healthcare interventions. BMJ 2017; 358: j4008.",
        overall_judgement_function=amstar2_overall,
        domains=list(domains_map.values()),
    )


def _robis_domain_judgement(domain: Domain) -> str | None:
    if domain.explicit_judgement in {"Low", "High", "Unclear"}:
        return domain.explicit_judgement
    answers = [q.effective_answer for q in domain.questions]
    if any(a is None for a in answers):
        return None
    if any(a in {"No", "Probably No"} for a in answers):
        return "High"
    if any(a == "No Information" for a in answers):
        return "Unclear"
    return "Low"


def _robis_overall(framework: Framework) -> str | None:
    judgements = [d.judgement for d in framework.domains]
    if not judgements or any(j is None for j in judgements):
        return None
    if any(j == "High" for j in judgements):
        return "High"
    if any(j == "Unclear" for j in judgements):
        return "Some concerns"
    return "Low"


def get_robis_framework() -> Framework:
    """ROBIS: Risk Of Bias In Systematic Reviews (Phase 2: 4 domains)."""
    return Framework(
        tool_id="robis",
        name="ROBIS (Risk of Bias in Systematic Reviews)",
        version="2016",
        robvis_tool="Generic",
        study_design="Systematic Review / Umbrella Review",
        citation="Whiting P, Savović J, Higgins JPT, et al. ROBIS: A new tool to assess risk of bias in systematic reviews was developed. J Clin Epidemiol 2016; 69: 225-234.",
        overall_judgement_function=_robis_overall,
        domains=[
            Domain(
                index=1,
                short_name="D1",
                name="Study eligibility criteria",
                judgement_function=_robis_domain_judgement,
                questions=[
                    Question(code="1.1", index=1.1, question="1.1: Did the review adhere to pre-defined objectives and eligibility criteria?", allowed_answers=ROBIS_ANSWERS),
                    Question(code="1.2", index=1.2, question="1.2: Were the eligibility criteria appropriate for the review question?", allowed_answers=ROBIS_ANSWERS),
                    Question(code="1.3", index=1.3, question="1.3: Were eligibility criteria unambiguous?", allowed_answers=ROBIS_ANSWERS),
                    Question(code="1.4", index=1.4, question="1.4: Were restrictions on study characteristics appropriate?", allowed_answers=ROBIS_ANSWERS),
                    Question(code="1.5", index=1.5, question="1.5: Were restrictions on sources of information appropriate?", allowed_answers=ROBIS_ANSWERS),
                ],
            ),
            Domain(
                index=2,
                short_name="D2",
                name="Identification and selection of studies",
                judgement_function=_robis_domain_judgement,
                questions=[
                    Question(code="2.1", index=2.1, question="2.1: Did the search include an appropriate range of databases/electronic sources?", allowed_answers=ROBIS_ANSWERS),
                    Question(code="2.2", index=2.2, question="2.2: Were methods additional to database searching used?", allowed_answers=ROBIS_ANSWERS),
                    Question(code="2.3", index=2.3, question="2.3: Were the search terms and structure likely to retrieve as many eligible studies as possible?", allowed_answers=ROBIS_ANSWERS),
                    Question(code="2.4", index=2.4, question="2.4: Were restrictions based on date, publication format, or language appropriate?", allowed_answers=ROBIS_ANSWERS),
                    Question(code="2.5", index=2.5, question="2.5: Were efforts made to minimise error in selection of studies?", allowed_answers=ROBIS_ANSWERS),
                ],
            ),
            Domain(
                index=3,
                short_name="D3",
                name="Data collection and study appraisal",
                judgement_function=_robis_domain_judgement,
                questions=[
                    Question(code="3.1", index=3.1, question="3.1: Were efforts made to minimise error in data collection?", allowed_answers=ROBIS_ANSWERS),
                    Question(code="3.2", index=3.2, question="3.2: Were sufficient study characteristics available for review authors and readers?", allowed_answers=ROBIS_ANSWERS),
                    Question(code="3.3", index=3.3, question="3.3: Were all relevant study results collected for use in the synthesis?", allowed_answers=ROBIS_ANSWERS),
                    Question(code="3.4", index=3.4, question="3.4: Was risk of bias formally assessed using appropriate criteria?", allowed_answers=ROBIS_ANSWERS),
                    Question(code="3.5", index=3.5, question="3.5: Were efforts made to minimise error in risk-of-bias assessment?", allowed_answers=ROBIS_ANSWERS),
                ],
            ),
            Domain(
                index=4,
                short_name="D4",
                name="Synthesis and findings",
                judgement_function=_robis_domain_judgement,
                questions=[
                    Question(code="4.1", index=4.1, question="4.1: Did the synthesis include all studies that it should?", allowed_answers=ROBIS_ANSWERS),
                    Question(code="4.2", index=4.2, question="4.2: Were all pre-defined analyses reported or departures explained?", allowed_answers=ROBIS_ANSWERS),
                    Question(code="4.3", index=4.3, question="4.3: Was the synthesis appropriate given the similarity in questions, designs, and outcomes?", allowed_answers=ROBIS_ANSWERS),
                    Question(code="4.4", index=4.4, question="4.4: Was between-study variation (heterogeneity) minimal or addressed?", allowed_answers=ROBIS_ANSWERS),
                    Question(code="4.5", index=4.5, question="4.5: Were the findings robust (e.g. funnel plot, sensitivity analyses)?", allowed_answers=ROBIS_ANSWERS),
                    Question(code="4.6", index=4.6, question="4.6: Were biases in primary studies minimal or addressed in the synthesis?", allowed_answers=ROBIS_ANSWERS),
                ],
            ),
        ],
    )
