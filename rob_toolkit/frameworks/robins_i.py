from rob_toolkit.types import Domain, Framework, Question

STD_ANSWERS = [
    "Yes",
    "Probably Yes",
    "Probably No",
    "No",
    "No Information",
    "Not Applicable",
]

ROBINS_I_LEVELS = ["Low", "Moderate", "Serious", "Critical", "No information"]

YES = {"Yes", "Probably Yes"}
NO = {"No", "Probably No"}
NI = {"No Information"}


def _ans(domain: Domain, code: str) -> str | None:
    for q in domain.questions:
        if q.code == code:
            return q.effective_answer
    return None


def _robins_i_domain_judgement_fallback(domain: Domain) -> str | None:
    """Use explicit domain judgement if provided; otherwise derive conservatively from signaling items."""
    if domain.explicit_judgement in ROBINS_I_LEVELS:
        return domain.explicit_judgement
    return None


def _d1_confounding(domain: Domain) -> str | None:
    q1 = _ans(domain, "1.1")
    if q1 is None:
        return None
    if q1 in NO:
        return "Low"
    if domain.explicit_judgement in ROBINS_I_LEVELS:
        return domain.explicit_judgement
    q4 = _ans(domain, "1.4")
    q5 = _ans(domain, "1.5")
    q6 = _ans(domain, "1.6")
    if q6 in NO:
        return "Critical" if q4 in NO else "Serious"
    if q5 in YES:
        return "Serious"
    if q4 in YES and q6 in YES:
        return "Moderate"
    if NI & {a for a in (q4, q5, q6) if a}:
        return "No information"
    return "Moderate"


def _d2_selection(domain: Domain) -> str | None:
    if domain.explicit_judgement in ROBINS_I_LEVELS:
        return domain.explicit_judgement
    q1 = _ans(domain, "2.1")
    q4 = _ans(domain, "2.4")
    if None in (q1, q4):
        return None
    if q1 in NO and q4 in YES:
        return "Low"
    q5 = _ans(domain, "2.5")
    if q1 in YES and q5 in NO:
        return "Serious"
    if q4 in NO and q5 in NO:
        return "Serious"
    return "Moderate"


def _d3_classification(domain: Domain) -> str | None:
    if domain.explicit_judgement in ROBINS_I_LEVELS:
        return domain.explicit_judgement
    q1 = _ans(domain, "3.1")
    q2 = _ans(domain, "3.2")
    q3 = _ans(domain, "3.3")
    if None in (q1, q2, q3):
        return None
    if q1 in YES and q2 in YES and q3 in NO:
        return "Low"
    if q3 in YES:
        return "Serious"
    if q1 in NO or q2 in NO:
        return "Moderate"
    return "No information"


def _d4_deviations(domain: Domain) -> str | None:
    if domain.explicit_judgement in ROBINS_I_LEVELS:
        return domain.explicit_judgement
    q1 = _ans(domain, "4.1")
    q3 = _ans(domain, "4.3")
    if q1 is None:
        return None
    if q1 in NO and (q3 in YES or q3 is None):
        return "Low"
    if q1 in YES and q3 in NO:
        return "Serious"
    return "Moderate"


def _d5_missing(domain: Domain) -> str | None:
    if domain.explicit_judgement in ROBINS_I_LEVELS:
        return domain.explicit_judgement
    q1 = _ans(domain, "5.1")
    q4 = _ans(domain, "5.4")
    if q1 is None:
        return None
    if q1 in YES:
        return "Low"
    if q4 in YES:
        return "Moderate"
    if q4 in NO:
        return "Serious"
    return "No information"


def _d6_measurement(domain: Domain) -> str | None:
    if domain.explicit_judgement in ROBINS_I_LEVELS:
        return domain.explicit_judgement
    q1 = _ans(domain, "6.1")
    q2 = _ans(domain, "6.2")
    q3 = _ans(domain, "6.3")
    if None in (q1, q2, q3):
        return None
    if q1 in NO and q2 in NO and q3 in YES:
        return "Low"
    if q1 in YES and q3 in NO:
        return "Serious"
    return "Moderate"


def _d7_reporting(domain: Domain) -> str | None:
    if domain.explicit_judgement in ROBINS_I_LEVELS:
        return domain.explicit_judgement
    q1 = _ans(domain, "7.1")
    q2 = _ans(domain, "7.2")
    q3 = _ans(domain, "7.3")
    if None in (q1, q2, q3):
        return None
    if q1 in NO and q2 in NO and q3 in NO:
        return "Low"
    if q1 in YES or q2 in YES or q3 in YES:
        return "Serious"
    return "Moderate"


def robins_i_overall(framework: Framework) -> str | None:
    """ROBINS-I overall judgement equals the worst domain judgement (Low < Moderate < Serious < Critical)."""
    rank = {"low": 0, "moderate": 1, "serious": 2, "critical": 3}
    inv = {0: "Low", 1: "Moderate", 2: "Serious", 3: "Critical"}
    judgements = [d.judgement for d in framework.domains if not d.is_overall]
    if not judgements or any(j is None for j in judgements):
        return None
    if all((j or "").lower() == "no information" for j in judgements):
        return "No information"
    scores = [rank[(j or "").lower()] for j in judgements if (j or "").lower() in rank]
    if not scores:
        return "No information"
    worst = max(scores)
    return inv[worst]


def get_robins_i_framework() -> Framework:
    """ROBINS-I: Risk Of Bias In Non-randomized Studies - of Interventions (7 domains)."""
    return Framework(
        tool_id="robins_i",
        name="ROBINS-I (Non-Randomized Studies of Interventions)",
        version="2016 (with ROBINS-I V2 domain mapping notes)",
        robvis_tool="ROBINS-I",
        study_design="Non-Randomized Study of Interventions (NRSI / Quasi-Experimental / Cohort of Intervention)",
        citation="Sterne JAC, Hernán MA, Reeves BC, et al. ROBINS-I: a tool for assessing risk of bias in non-randomised studies of interventions. BMJ 2016; 355: i4919.",
        overall_judgement_function=robins_i_overall,
        domains=[
            Domain(
                index=1,
                short_name="D1",
                name="Bias due to confounding",
                judgement_function=_d1_confounding,
                questions=[
                    Question(
                        code="1.1",
                        index=1.1,
                        question="Question 1.1: Is there potential for confounding of the effect of intervention in this study?",
                        allowed_answers=["Yes", "Probably Yes", "Probably No", "No"],
                    ),
                    Question(
                        code="1.2",
                        index=1.2,
                        question="Question 1.2: If Y/PY to 1.1: Was the analysis based on splitting participants' follow up time according to intervention received?",
                        allowed_answers=STD_ANSWERS,
                    ),
                    Question(
                        code="1.3",
                        index=1.3,
                        question="Question 1.3: If Y/PY to 1.2: Were intervention discontinuations or switches likely to be related to factors that are prognostic for the outcome?",
                        allowed_answers=STD_ANSWERS,
                    ),
                    Question(
                        code="1.4",
                        index=1.4,
                        question="Question 1.4: Did the authors use an appropriate analysis method that controlled for all the important confounding domains?",
                        allowed_answers=STD_ANSWERS,
                    ),
                    Question(
                        code="1.5",
                        index=1.5,
                        question="Question 1.5: Did the authors control for any post-intervention variables that could have been affected by the intervention?",
                        allowed_answers=STD_ANSWERS,
                    ),
                    Question(
                        code="1.6",
                        index=1.6,
                        question="Question 1.6: Were confounding domains that were controlled for measured validly and reliably by the variables available in this study?",
                        allowed_answers=STD_ANSWERS,
                    ),
                ],
            ),
            Domain(
                index=2,
                short_name="D2",
                name="Bias in selection of participants into the study",
                judgement_function=_d2_selection,
                questions=[
                    Question(
                        code="2.1",
                        index=2.1,
                        question="Question 2.1: Was selection of participants into the study (or into the analysis) based on participant characteristics observed after the start of intervention?",
                        allowed_answers=STD_ANSWERS,
                    ),
                    Question(
                        code="2.2",
                        index=2.2,
                        question="Question 2.2: If Y/PY to 2.1: Were the post-intervention variables that influenced selection likely to be associated with intervention?",
                        allowed_answers=STD_ANSWERS,
                    ),
                    Question(
                        code="2.3",
                        index=2.3,
                        question="Question 2.3: If Y/PY to 2.2: Were the post-intervention variables that influenced selection likely to be influenced by the outcome or a cause of the outcome?",
                        allowed_answers=STD_ANSWERS,
                    ),
                    Question(
                        code="2.4",
                        index=2.4,
                        question="Question 2.4: Do start of follow-up and start of intervention coincide for most participants?",
                        allowed_answers=STD_ANSWERS,
                    ),
                    Question(
                        code="2.5",
                        index=2.5,
                        question="Question 2.5: If Y/PY to 2.2 and 2.3, or N/PN to 2.4: Were adjustment techniques used that are likely to correct for the presence of selection biases?",
                        allowed_answers=STD_ANSWERS,
                    ),
                ],
            ),
            Domain(
                index=3,
                short_name="D3",
                name="Bias in classification of interventions",
                judgement_function=_d3_classification,
                questions=[
                    Question(
                        code="3.1",
                        index=3.1,
                        question="Question 3.1: Were intervention groups clearly defined?",
                        allowed_answers=STD_ANSWERS,
                    ),
                    Question(
                        code="3.2",
                        index=3.2,
                        question="Question 3.2: Was the information used to define intervention groups recorded at the start of the intervention?",
                        allowed_answers=STD_ANSWERS,
                    ),
                    Question(
                        code="3.3",
                        index=3.3,
                        question="Question 3.3: Could classification of intervention status have been affected by knowledge of the outcome or risk of the outcome?",
                        allowed_answers=STD_ANSWERS,
                    ),
                ],
            ),
            Domain(
                index=4,
                short_name="D4",
                name="Bias due to deviations from intended interventions",
                judgement_function=_d4_deviations,
                questions=[
                    Question(
                        code="4.1",
                        index=4.1,
                        question="Question 4.1: Were there deviations from the intended intervention beyond what would be expected in usual practice?",
                        allowed_answers=STD_ANSWERS,
                    ),
                    Question(
                        code="4.2",
                        index=4.2,
                        question="Question 4.2: If Y/PY to 4.1: Were these deviations from intended intervention unbalanced between groups and likely to have affected the outcome?",
                        allowed_answers=STD_ANSWERS,
                    ),
                    Question(
                        code="4.3",
                        index=4.3,
                        question="Question 4.3: Were important co-interventions balanced across intervention groups?",
                        allowed_answers=STD_ANSWERS,
                    ),
                ],
            ),
            Domain(
                index=5,
                short_name="D5",
                name="Bias due to missing data",
                judgement_function=_d5_missing,
                questions=[
                    Question(
                        code="5.1",
                        index=5.1,
                        question="Question 5.1: Were outcome data available for all, or nearly all, participants?",
                        allowed_answers=STD_ANSWERS,
                    ),
                    Question(
                        code="5.2",
                        index=5.2,
                        question="Question 5.2: Were participants excluded due to missing data on intervention status?",
                        allowed_answers=STD_ANSWERS,
                    ),
                    Question(
                        code="5.3",
                        index=5.3,
                        question="Question 5.3: Were participants excluded due to missing data on other variables needed for the analysis?",
                        allowed_answers=STD_ANSWERS,
                    ),
                    Question(
                        code="5.4",
                        index=5.4,
                        question="Question 5.4: If PN/N to 5.1, or Y/PY to 5.2 or 5.3: Are the proportion of participants and reasons for missing data similar across interventions (or were appropriate statistical methods used to account for missing data)?",
                        allowed_answers=STD_ANSWERS,
                    ),
                ],
            ),
            Domain(
                index=6,
                short_name="D6",
                name="Bias in measurement of outcomes",
                judgement_function=_d6_measurement,
                questions=[
                    Question(
                        code="6.1",
                        index=6.1,
                        question="Question 6.1: Could the outcome measure have been influenced by knowledge of the intervention received?",
                        allowed_answers=STD_ANSWERS,
                    ),
                    Question(
                        code="6.2",
                        index=6.2,
                        question="Question 6.2: Were outcome assessors aware of the intervention received by study participants?",
                        allowed_answers=STD_ANSWERS,
                    ),
                    Question(
                        code="6.3",
                        index=6.3,
                        question="Question 6.3: Were the methods of outcome assessment comparable across intervention groups?",
                        allowed_answers=STD_ANSWERS,
                    ),
                    Question(
                        code="6.4",
                        index=6.4,
                        question="Question 6.4: Were any systematic errors in measurement of the outcome related to intervention received?",
                        allowed_answers=STD_ANSWERS,
                    ),
                ],
            ),
            Domain(
                index=7,
                short_name="D7",
                name="Bias in selection of the reported result",
                judgement_function=_d7_reporting,
                questions=[
                    Question(
                        code="7.1",
                        index=7.1,
                        question="Question 7.1: Is the reported effect estimate likely to be selected, on the basis of the results, from multiple outcome measurements within the outcome domain?",
                        allowed_answers=STD_ANSWERS,
                    ),
                    Question(
                        code="7.2",
                        index=7.2,
                        question="Question 7.2: Is the reported effect estimate likely to be selected, on the basis of the results, from multiple analyses of the intervention-outcome relationship?",
                        allowed_answers=STD_ANSWERS,
                    ),
                    Question(
                        code="7.3",
                        index=7.3,
                        question="Question 7.3: Is the reported effect estimate likely to be selected, on the basis of the results, from different subgroups?",
                        allowed_answers=STD_ANSWERS,
                    ),
                ],
            ),
        ],
    )
