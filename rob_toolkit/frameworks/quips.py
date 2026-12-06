from rob_toolkit.types import Domain, Framework, Question

QUIPS_ITEM_ANSWERS = ["Yes", "Partial", "No", "Unsure"]
QUIPS_LEVELS = ["Low", "Moderate", "High"]


def _quips_domain_judgement(domain: Domain) -> str | None:
    if domain.explicit_judgement in QUIPS_LEVELS:
        return domain.explicit_judgement
    answers = [q.effective_answer for q in domain.questions]
    if not answers or any(a is None for a in answers):
        return None
    if any(a == "No" for a in answers):
        return "High"
    if any(a in {"Partial", "Unsure"} for a in answers):
        return "Moderate"
    return "Low"


def _quips_overall(framework: Framework) -> str | None:
    judgements = [d.judgement for d in framework.domains if not d.is_overall]
    if not judgements or any(j is None for j in judgements):
        return None
    lows = [j.lower() for j in judgements if j is not None]
    if any(j == "high" for j in lows):
        return "High"
    if any(j == "moderate" for j in lows):
        return "Moderate"
    return "Low"


def get_quips_framework() -> Framework:
    """QUIPS: Quality In Prognosis Studies (Hayden et al., Ann Intern Med 2013)."""
    return Framework(
        tool_id="quips",
        name="QUIPS (Prognostic Factor Studies)",
        version="2013",
        robvis_tool="QUIPS",
        study_design="Prognostic Factor / Prognosis Study",
        citation="Hayden JA, van der Windt DA, Cartwright JL, Côté P, Bombardier C. Assessing bias in studies of prognostic factors. Ann Intern Med 2013; 158(4): 280-286.",
        overall_judgement_function=_quips_overall,
        domains=[
            Domain(
                index=1,
                short_name="D1",
                name="Bias due to participation",
                judgement_function=_quips_domain_judgement,
                questions=[
                    Question(
                        code="1.1",
                        index=1.1,
                        question="1.1: Are the source population, sampling frame, recruitment period/place, and inclusion/exclusion criteria adequately described with adequate participation?",
                        allowed_answers=QUIPS_ITEM_ANSWERS,
                    ),
                    Question(
                        code="1.2",
                        index=1.2,
                        question="1.2: Is the baseline study sample adequately described for key characteristics?",
                        allowed_answers=QUIPS_ITEM_ANSWERS,
                    ),
                ],
            ),
            Domain(
                index=2,
                short_name="D2",
                name="Bias due to attrition",
                judgement_function=_quips_domain_judgement,
                questions=[
                    Question(
                        code="2.1",
                        index=2.1,
                        question="2.1: Is the response/follow-up rate adequate and are reasons for loss to follow-up described?",
                        allowed_answers=QUIPS_ITEM_ANSWERS,
                    ),
                    Question(
                        code="2.2",
                        index=2.2,
                        question="2.2: Are there no important differences between completers and non-completers (or missing data properly handled)?",
                        allowed_answers=QUIPS_ITEM_ANSWERS,
                    ),
                ],
            ),
            Domain(
                index=3,
                short_name="D3",
                name="Bias due to prognostic factor measurement",
                judgement_function=_quips_domain_judgement,
                questions=[
                    Question(
                        code="3.1",
                        index=3.1,
                        question="3.1: Is a clear definition of the prognostic factor provided and measured validly, reliably, and identically for all participants?",
                        allowed_answers=QUIPS_ITEM_ANSWERS,
                    ),
                    Question(
                        code="3.2",
                        index=3.2,
                        question="3.2: Is the proportion of participants with complete prognostic factor data adequate (or appropriate imputation used)?",
                        allowed_answers=QUIPS_ITEM_ANSWERS,
                    ),
                ],
            ),
            Domain(
                index=4,
                short_name="D4",
                name="Bias due to outcome measurement",
                judgement_function=_quips_domain_judgement,
                questions=[
                    Question(
                        code="4.1",
                        index=4.1,
                        question="4.1: Is a clear definition of the outcome provided and measured validly, reliably, and identically across participants without influence from prognostic factor knowledge?",
                        allowed_answers=QUIPS_ITEM_ANSWERS,
                    ),
                ],
            ),
            Domain(
                index=5,
                short_name="D5",
                name="Bias due to confounding",
                judgement_function=_quips_domain_judgement,
                questions=[
                    Question(
                        code="5.1",
                        index=5.1,
                        question="5.1: Are all important confounders defined, validly/reliably measured, and appropriately accounted for in design or multivariable analysis?",
                        allowed_answers=QUIPS_ITEM_ANSWERS,
                    ),
                ],
            ),
            Domain(
                index=6,
                short_name="D6",
                name="Bias in statistical analysis and reporting",
                judgement_function=_quips_domain_judgement,
                questions=[
                    Question(
                        code="6.1",
                        index=6.1,
                        question="6.1: Is the analytic strategy/model building appropriate and free from selective reporting of results?",
                        allowed_answers=QUIPS_ITEM_ANSWERS,
                    ),
                ],
            ),
        ],
    )
