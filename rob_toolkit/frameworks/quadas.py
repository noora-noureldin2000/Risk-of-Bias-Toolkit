from rob_toolkit.types import Domain, Framework, Question

Q2_ANSWERS = ["Yes", "No", "Unclear"]
Q3_ANSWERS = [
    "Yes",
    "Probably Yes",
    "Probably No",
    "No",
    "No Information",
]


def _quadas2_domain_judgement(domain: Domain) -> str | None:
    if domain.explicit_judgement in {"Low", "High", "Some concerns", "Unclear"}:
        # Map Unclear -> No information for robvis QUADAS-2 compatibility if needed
        return domain.explicit_judgement
    answers = [q.effective_answer for q in domain.questions]
    if not answers or any(a is None for a in answers):
        return None
    if any(a == "No" for a in answers):
        return "High"
    if any(a == "Unclear" for a in answers):
        return "Some concerns"
    return "Low"


def _quadas3_domain_judgement(domain: Domain) -> str | None:
    if domain.explicit_judgement in {"Low", "High", "Insufficient Information", "Some concerns"}:
        return domain.explicit_judgement
    answers = [q.effective_answer for q in domain.questions]
    if not answers or any(a is None for a in answers):
        return None
    if all(a == "No Information" for a in answers):
        return "Insufficient Information"
    # Note: in QUADAS-3, favorable answers depend on question phrasing; explicit_judgement is preferred
    return "Low" if all(a in {"Yes", "Probably Yes"} for a in answers) else "High"


def _quadas_overall(framework: Framework) -> str | None:
    judgements = [d.judgement for d in framework.domains if not d.is_overall]
    if not judgements or any(j is None for j in judgements):
        return None
    lows = [j.lower() for j in judgements if j is not None]
    if any(j == "high" for j in lows):
        return "High"
    if any(j in {"some concerns", "unclear", "insufficient information"} for j in lows):
        return "Some concerns"
    return "Low"


def get_quadas2_framework() -> Framework:
    """QUADAS-2: Quality Assessment of Diagnostic Accuracy Studies-2."""
    return Framework(
        tool_id="quadas_2",
        name="QUADAS-2 (Diagnostic Test Accuracy Studies)",
        version="2011",
        robvis_tool="QUADAS-2",
        study_design="Diagnostic Test Accuracy (DTA) Study",
        citation="Whiting PF, Rutjes AWS, Westwood ME, et al. QUADAS-2: a revised tool for the quality assessment of diagnostic accuracy studies. Ann Intern Med 2011; 155(8): 529-536.",
        overall_judgement_function=_quadas_overall,
        domains=[
            Domain(
                index=1,
                short_name="D1",
                name="Patient selection",
                applicability_question="Are there concerns that the included patients and setting do not match the review question?",
                judgement_function=_quadas2_domain_judgement,
                questions=[
                    Question(
                        code="1.1",
                        index=1.1,
                        question="1.1: Was a consecutive or random sample of patients enrolled?",
                        allowed_answers=Q2_ANSWERS,
                    ),
                    Question(
                        code="1.2",
                        index=1.2,
                        question="1.2: Was a case-control design avoided?",
                        allowed_answers=Q2_ANSWERS,
                    ),
                    Question(
                        code="1.3",
                        index=1.3,
                        question="1.3: Did the study avoid inappropriate exclusions?",
                        allowed_answers=Q2_ANSWERS,
                    ),
                ],
            ),
            Domain(
                index=2,
                short_name="D2",
                name="Index test",
                applicability_question="Are there concerns that the index test, its conduct, or its interpretation differ from the review question?",
                judgement_function=_quadas2_domain_judgement,
                questions=[
                    Question(
                        code="2.1",
                        index=2.1,
                        question="2.1: Were the index test results interpreted without knowledge of the results of the reference standard?",
                        allowed_answers=Q2_ANSWERS,
                    ),
                    Question(
                        code="2.2",
                        index=2.2,
                        question="2.2: If a threshold was used, was it pre-specified?",
                        allowed_answers=Q2_ANSWERS + ["Not Applicable"],
                    ),
                ],
            ),
            Domain(
                index=3,
                short_name="D3",
                name="Reference standard",
                applicability_question="Are there concerns that the target condition as defined by the reference standard does not match the review question?",
                judgement_function=_quadas2_domain_judgement,
                questions=[
                    Question(
                        code="3.1",
                        index=3.1,
                        question="3.1: Is the reference standard likely to correctly classify the target condition?",
                        allowed_answers=Q2_ANSWERS,
                    ),
                    Question(
                        code="3.2",
                        index=3.2,
                        question="3.2: Were the reference standard results interpreted without knowledge of the results of the index test?",
                        allowed_answers=Q2_ANSWERS,
                    ),
                ],
            ),
            Domain(
                index=4,
                short_name="D4",
                name="Flow and timing",
                judgement_function=_quadas2_domain_judgement,
                questions=[
                    Question(
                        code="4.1",
                        index=4.1,
                        question="4.1: Was there an appropriate interval between index test(s) and reference standard?",
                        allowed_answers=Q2_ANSWERS,
                    ),
                    Question(
                        code="4.2",
                        index=4.2,
                        question="4.2: Did all patients receive a reference standard?",
                        allowed_answers=Q2_ANSWERS,
                    ),
                    Question(
                        code="4.3",
                        index=4.3,
                        question="4.3: Did all patients receive the same reference standard?",
                        allowed_answers=Q2_ANSWERS,
                    ),
                    Question(
                        code="4.4",
                        index=4.4,
                        question="4.4: Were all patients included in the analysis?",
                        allowed_answers=Q2_ANSWERS,
                    ),
                ],
            ),
        ],
    )


def get_quadas3_framework() -> Framework:
    """QUADAS-3 (February 2026): Estimate-level assessment across Participants, Index Test, Target Condition, Analysis."""
    return Framework(
        tool_id="quadas_3",
        name="QUADAS-3 (Diagnostic Test Accuracy — 2026 Update)",
        version="2026 (February 2026)",
        robvis_tool="Generic",
        study_design="Diagnostic Test Accuracy (DTA) Study — Estimate-level",
        citation="Whiting PF, et al. QUADAS-3: an updated tool for assessing risk of bias and applicability in diagnostic accuracy studies (2026).",
        overall_judgement_function=_quadas_overall,
        domains=[
            Domain(
                index=1,
                short_name="D1",
                name="Participants (QUADAS-3)",
                applicability_question="Are there applicability concerns that the participant spectrum differs from the review question?",
                judgement_function=_quadas3_domain_judgement,
                questions=[
                    Question(
                        code="1.1",
                        index=1.1,
                        question="1.1: Were participants enrolled prospectively from a single group of consecutive or random eligible individuals?",
                        allowed_answers=Q3_ANSWERS,
                    ),
                    Question(
                        code="1.2",
                        index=1.2,
                        question="1.2: Was a two-gate (case-control) recruitment design avoided?",
                        allowed_answers=Q3_ANSWERS,
                    ),
                    Question(
                        code="1.3",
                        index=1.3,
                        question="1.3: Were inappropriate participant exclusions avoided?",
                        allowed_answers=Q3_ANSWERS,
                    ),
                    Question(
                        code="1.4",
                        index=1.4,
                        question="1.4: Was the participant spectrum representative of the intended clinical use setting?",
                        allowed_answers=Q3_ANSWERS,
                    ),
                ],
            ),
            Domain(
                index=2,
                short_name="D2",
                name="Index Test (QUADAS-3)",
                applicability_question="Are there applicability concerns regarding index test conduct, execution, or thresholds?",
                judgement_function=_quadas3_domain_judgement,
                questions=[
                    Question(
                        code="2.1",
                        index=2.1,
                        question="2.1: Was the index test conducted and interpreted according to standard/recommended practice for its intended role?",
                        allowed_answers=Q3_ANSWERS,
                    ),
                    Question(
                        code="2.2",
                        index=2.2,
                        question="2.2: Were index test interpreters blinded to the target condition / reference standard results?",
                        allowed_answers=Q3_ANSWERS,
                    ),
                    Question(
                        code="2.3",
                        index=2.3,
                        question="2.3: If a positivity threshold was used for this accuracy estimate, was it pre-specified rather than data-driven?",
                        allowed_answers=Q3_ANSWERS + ["Not Applicable"],
                    ),
                    Question(
                        code="2.4",
                        index=2.4,
                        question="2.4: Were uninterpretable or indeterminate index test results handled appropriately without selective omission?",
                        allowed_answers=Q3_ANSWERS,
                    ),
                ],
            ),
            Domain(
                index=3,
                short_name="D3",
                name="Target Condition (QUADAS-3)",
                applicability_question="Are there applicability concerns that the target condition definition diverges from the review question?",
                judgement_function=_quadas3_domain_judgement,
                questions=[
                    Question(
                        code="3.1",
                        index=3.1,
                        question="3.1: Was the target condition clearly defined and aligned with the synthesis question?",
                        allowed_answers=Q3_ANSWERS,
                    ),
                    Question(
                        code="3.2",
                        index=3.2,
                        question="3.2: Is the reference standard likely to correctly classify the target condition?",
                        allowed_answers=Q3_ANSWERS,
                    ),
                    Question(
                        code="3.3",
                        index=3.3,
                        question="3.3: Were reference standard assessors blinded to the index test results?",
                        allowed_answers=Q3_ANSWERS,
                    ),
                    Question(
                        code="3.4",
                        index=3.4,
                        question="3.4: Was incorporation bias avoided (index test not part of the reference standard definition)?",
                        allowed_answers=Q3_ANSWERS,
                    ),
                    Question(
                        code="3.5",
                        index=3.5,
                        question="3.5: Did all participants receive the same reference standard (avoiding differential verification bias)?",
                        allowed_answers=Q3_ANSWERS,
                    ),
                    Question(
                        code="3.6",
                        index=3.6,
                        question="3.6: Was the time interval between index test and reference standard short enough to avoid disease progression/change?",
                        allowed_answers=Q3_ANSWERS,
                    ),
                ],
            ),
            Domain(
                index=4,
                short_name="D4",
                name="Analysis (QUADAS-3)",
                judgement_function=_quadas3_domain_judgement,
                questions=[
                    Question(
                        code="4.1",
                        index=4.1,
                        question="4.1: Were all enrolled/eligible participants accounted for and included in the 2x2 table or accuracy estimate?",
                        allowed_answers=Q3_ANSWERS,
                    ),
                    Question(
                        code="4.2",
                        index=4.2,
                        question="4.2: Was missing or inconclusive reference standard data handled appropriately without bias?",
                        allowed_answers=Q3_ANSWERS,
                    ),
                    Question(
                        code="4.3",
                        index=4.3,
                        question="4.3: Was the unit of analysis appropriate (e.g. patient-level vs lesion/sample-level clustering accounted for)?",
                        allowed_answers=Q3_ANSWERS,
                    ),
                    Question(
                        code="4.4",
                        index=4.4,
                        question="4.4: Were appropriate statistical methods used to compute accuracy metrics (sensitivity, specificity, AUC, CIs)?",
                        allowed_answers=Q3_ANSWERS,
                    ),
                    Question(
                        code="4.5",
                        index=4.5,
                        question="4.5: Was this accuracy estimate free from selective reporting across multiple thresholds or subgroups?",
                        allowed_answers=Q3_ANSWERS,
                    ),
                    Question(
                        code="4.6",
                        index=4.6,
                        question="4.6: Were pre-specified subgroup/covariate analyses followed without post-hoc data dredging?",
                        allowed_answers=Q3_ANSWERS,
                    ),
                ],
            ),
        ],
    )
