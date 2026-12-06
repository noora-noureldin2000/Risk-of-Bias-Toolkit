from rob_toolkit.types import Domain, Framework, Question

STD_ANSWERS = [
    "Yes",
    "Probably Yes",
    "Probably No",
    "No",
    "No Information",
    "Not Applicable",
]

ROBINS_E_LEVELS = ["Low", "Some concerns", "High", "Very high", "No information"]


def _domain_judgement(domain: Domain) -> str | None:
    if domain.explicit_judgement in ROBINS_E_LEVELS:
        return domain.explicit_judgement
    # Conservative synthesis from signaling answers if explicit not yet set
    answers = [
        q.effective_answer for q in domain.questions if q.effective_answer is not None
    ]
    if not answers:
        return None
    if all(a == "No Information" for a in answers):
        return "No information"
    return "Some concerns"


def robins_e_overall(framework: Framework) -> str | None:
    """ROBINS-E overall judgement: Low < Some concerns < High < Very high."""
    rank = {"low": 0, "some concerns": 1, "high": 2, "very high": 3}
    inv = {0: "Low", 1: "Some concerns", 2: "High", 3: "Very high"}
    judgements = [d.judgement for d in framework.domains if not d.is_overall]
    if not judgements or any(j is None for j in judgements):
        return None
    scores = [rank[(j or "").lower()] for j in judgements if (j or "").lower() in rank]
    if not scores:
        return "No information"
    return inv[max(scores)]


def get_robins_e_framework() -> Framework:
    """ROBINS-E: Risk Of Bias In Non-randomized Studies - of Exposures (7 domains)."""
    return Framework(
        tool_id="robins_e",
        name="ROBINS-E (Non-Randomized Studies of Exposures)",
        version="2023 (June 2023)",
        robvis_tool="ROBINS-E",
        study_design="Observational / Non-Randomized Study of Exposures (Environmental, Occupational, Dietary, Behavioral)",
        citation="Higgins JPT, Morgan RL, Rooney AA, et al. A tool to assess risk of bias in non-randomized studies of exposures (ROBINS-E). Environment International 2024; 186: 108602.",
        overall_judgement_function=robins_e_overall,
        domains=[
            Domain(
                index=1,
                short_name="D1",
                name="Bias due to confounding",
                judgement_function=_domain_judgement,
                questions=[
                    Question(
                        code="1.1",
                        index=1.1,
                        question="Question 1.1: Did the authors control for all important confounding factors for which control was necessary?",
                        allowed_answers=STD_ANSWERS,
                    ),
                    Question(
                        code="1.2",
                        index=1.2,
                        question="Question 1.2: Were confounding factors that were controlled for measured validly and reliably?",
                        allowed_answers=STD_ANSWERS,
                    ),
                    Question(
                        code="1.3",
                        index=1.3,
                        question="Question 1.3: Did the authors avoid adjusting for post-exposure variables that could be affected by the exposure (mediators/colliders)?",
                        allowed_answers=STD_ANSWERS,
                    ),
                ],
            ),
            Domain(
                index=2,
                short_name="D2",
                name="Bias arising from measurement of the exposure",
                judgement_function=_domain_judgement,
                questions=[
                    Question(
                        code="2.1",
                        index=2.1,
                        question="Question 2.1: Does the exposure measure in the study well-characterize the exposure metric and time window of interest?",
                        allowed_answers=STD_ANSWERS,
                    ),
                    Question(
                        code="2.2",
                        index=2.2,
                        question="Question 2.2: Was the method used to measure exposure sufficiently valid and free from differential misclassification related to the outcome?",
                        allowed_answers=STD_ANSWERS,
                    ),
                ],
            ),
            Domain(
                index=3,
                short_name="D3",
                name="Bias in selection of participants into the study (or into the analysis)",
                judgement_function=_domain_judgement,
                questions=[
                    Question(
                        code="3.1",
                        index=3.1,
                        question="Question 3.1: Was selection of participants into the study or analysis free from conditioning on post-exposure variables or immortal time bias?",
                        allowed_answers=STD_ANSWERS,
                    ),
                    Question(
                        code="3.2",
                        index=3.2,
                        question="Question 3.2: Did start of follow-up and start of exposure coincide (or was left-truncation properly handled)?",
                        allowed_answers=STD_ANSWERS,
                    ),
                ],
            ),
            Domain(
                index=4,
                short_name="D4",
                name="Bias due to post-exposure interventions",
                judgement_function=_domain_judgement,
                questions=[
                    Question(
                        code="4.1",
                        index=4.1,
                        question="Question 4.1: Were there important post-exposure interventions or co-exposures that differed according to exposure level and affected the outcome?",
                        allowed_answers=STD_ANSWERS,
                    ),
                ],
            ),
            Domain(
                index=5,
                short_name="D5",
                name="Bias due to missing data",
                judgement_function=_domain_judgement,
                questions=[
                    Question(
                        code="5.1",
                        index=5.1,
                        question="Question 5.1: Were data on exposure, outcome, and confounders available for all or nearly all eligible participants?",
                        allowed_answers=STD_ANSWERS,
                    ),
                    Question(
                        code="5.2",
                        index=5.2,
                        question="Question 5.2: If substantial missing data existed, did the analysis appropriately address missingness (e.g. multiple imputation or sensitivity analysis)?",
                        allowed_answers=STD_ANSWERS,
                    ),
                ],
            ),
            Domain(
                index=6,
                short_name="D6",
                name="Bias arising from measurement of the outcome",
                judgement_function=_domain_judgement,
                questions=[
                    Question(
                        code="6.1",
                        index=6.1,
                        question="Question 6.1: Was the outcome measured validly, comparably across exposure levels, and without differential error influenced by knowledge of exposure?",
                        allowed_answers=STD_ANSWERS,
                    ),
                ],
            ),
            Domain(
                index=7,
                short_name="D7",
                name="Bias in selection of the reported result",
                judgement_function=_domain_judgement,
                questions=[
                    Question(
                        code="7.1",
                        index=7.1,
                        question="Question 7.1: Was the reported result free from selective reporting across multiple outcome measures, analyses, or subgroups?",
                        allowed_answers=STD_ANSWERS,
                    ),
                ],
            ),
        ],
    )
