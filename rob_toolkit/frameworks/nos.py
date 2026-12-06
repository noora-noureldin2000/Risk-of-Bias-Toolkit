from rob_toolkit.types import Domain, Framework, Question

STAR_0_1 = ["1 star (Low risk)", "0 stars (High risk)", "No information"]
STAR_0_2 = [
    "2 stars (Controls most important + additional factor)",
    "1 star (Controls most important factor only)",
    "0 stars (No confounder control)",
]


def _stars_earned(answer: str | None) -> int:
    if not answer:
        return 0
    if answer.startswith("2 stars"):
        return 2
    if answer.startswith("1 star"):
        return 1
    return 0


def _nos_domain_judgement(max_stars: int):
    def _fn(domain: Domain) -> str | None:
        answers = [q.effective_answer for q in domain.questions]
        if any(a is None for a in answers):
            return None
        earned = sum(_stars_earned(a) for a in answers)
        if earned >= max_stars - 1 and earned > 0:
            return "Low"
        if earned >= max(1, max_stars // 2):
            return "Some concerns"
        return "High"

    return _fn


def _nos_overall(framework: Framework) -> str | None:
    """Calculate total NOS stars and AHRQ-style quality grade, returning robvis-compatible rating."""
    all_answers = [
        q.effective_answer
        for d in framework.domains
        for q in d.questions
    ]
    if not all_answers or any(a is None for a in all_answers):
        return None
    total_stars = sum(_stars_earned(a) for a in all_answers)
    max_possible = sum(
        2 if (q.allowed_answers and any(opt.startswith("2 stars") for opt in q.allowed_answers)) else 1
        for d in framework.domains
        for q in d.questions
    )
    framework.metadata["nos_total_stars"] = total_stars
    framework.metadata["nos_max_stars"] = max_possible
    if total_stars >= 7:
        framework.metadata["ahrq_quality"] = f"Good quality ({total_stars}/{max_possible} stars)"
        return "Low"
    if total_stars >= 4:
        framework.metadata["ahrq_quality"] = f"Fair quality ({total_stars}/{max_possible} stars)"
        return "Some concerns"
    framework.metadata["ahrq_quality"] = f"Poor quality ({total_stars}/{max_possible} stars)"
    return "High"


def get_nos_cohort_framework() -> Framework:
    """Newcastle-Ottawa Scale (NOS) for Cohort Studies (max 9 stars)."""
    return Framework(
        tool_id="nos_cohort",
        name="Newcastle-Ottawa Scale (NOS) — Cohort Studies",
        version="Standard 9-Star Cohort Scale",
        robvis_tool="Generic",
        study_design="Observational Cohort Study",
        citation="Wells GA, Shea B, O'Connell D, et al. The Newcastle-Ottawa Scale (NOS) for assessing the quality of nonrandomised studies in meta-analyses.",
        overall_judgement_function=_nos_overall,
        domains=[
            Domain(
                index=1,
                short_name="D1",
                name="Selection (Cohort, max 4 stars)",
                judgement_function=_nos_domain_judgement(4),
                questions=[
                    Question(
                        code="S1",
                        index=1.1,
                        question="Selection 1: Representativeness of the exposed cohort (1 star if truly or somewhat representative of average community cohort)",
                        allowed_answers=STAR_0_1,
                    ),
                    Question(
                        code="S2",
                        index=1.2,
                        question="Selection 2: Selection of the non-exposed cohort (1 star if drawn from the same community as the exposed cohort)",
                        allowed_answers=STAR_0_1,
                    ),
                    Question(
                        code="S3",
                        index=1.3,
                        question="Selection 3: Ascertainment of exposure (1 star if secure record or structured interview; 0 stars if written self-report or no description)",
                        allowed_answers=STAR_0_1,
                    ),
                    Question(
                        code="S4",
                        index=1.4,
                        question="Selection 4: Demonstration that outcome of interest was not present at start of study (1 star if Yes)",
                        allowed_answers=STAR_0_1,
                    ),
                ],
            ),
            Domain(
                index=2,
                short_name="D2",
                name="Comparability (max 2 stars)",
                judgement_function=_nos_domain_judgement(2),
                questions=[
                    Question(
                        code="C1",
                        index=2.1,
                        question="Comparability 1: Comparability of cohorts on the basis of the design or analysis (1 star for most important confounder; 2 stars if additional confounders also controlled)",
                        allowed_answers=STAR_0_2,
                    ),
                ],
            ),
            Domain(
                index=3,
                short_name="D3",
                name="Outcome (Cohort, max 3 stars)",
                judgement_function=_nos_domain_judgement(3),
                questions=[
                    Question(
                        code="O1",
                        index=3.1,
                        question="Outcome 1: Assessment of outcome (1 star if independent blind assessment or record linkage; 0 stars if self-report or no description)",
                        allowed_answers=STAR_0_1,
                    ),
                    Question(
                        code="O2",
                        index=3.2,
                        question="Outcome 2: Was follow-up long enough for outcomes to occur? (1 star if Yes)",
                        allowed_answers=STAR_0_1,
                    ),
                    Question(
                        code="O3",
                        index=3.3,
                        question="Outcome 3: Adequacy of follow up of cohorts (1 star if complete follow-up or <=20% lost with non-differential loss unlikely to introduce bias)",
                        allowed_answers=STAR_0_1,
                    ),
                ],
            ),
        ],
    )


def get_nos_case_control_framework() -> Framework:
    """Newcastle-Ottawa Scale (NOS) for Case-Control Studies (max 9 stars)."""
    return Framework(
        tool_id="nos_case_control",
        name="Newcastle-Ottawa Scale (NOS) — Case-Control Studies",
        version="Standard 9-Star Case-Control Scale",
        robvis_tool="Generic",
        study_design="Observational Case-Control Study",
        citation="Wells GA, Shea B, O'Connell D, et al. The Newcastle-Ottawa Scale (NOS) for assessing the quality of nonrandomised studies in meta-analyses.",
        overall_judgement_function=_nos_overall,
        domains=[
            Domain(
                index=1,
                short_name="D1",
                name="Selection (Case-Control, max 4 stars)",
                judgement_function=_nos_domain_judgement(4),
                questions=[
                    Question(
                        code="S1",
                        index=1.1,
                        question="Selection 1: Is the case definition adequate? (1 star if yes, with independent validation)",
                        allowed_answers=STAR_0_1,
                    ),
                    Question(
                        code="S2",
                        index=1.2,
                        question="Selection 2: Representativeness of the cases (1 star if consecutive or obviously representative series of cases)",
                        allowed_answers=STAR_0_1,
                    ),
                    Question(
                        code="S3",
                        index=1.3,
                        question="Selection 3: Selection of controls (1 star if community controls; 0 stars if hospital controls or no description)",
                        allowed_answers=STAR_0_1,
                    ),
                    Question(
                        code="S4",
                        index=1.4,
                        question="Selection 4: Definition of controls (1 star if no history of disease/endpoint)",
                        allowed_answers=STAR_0_1,
                    ),
                ],
            ),
            Domain(
                index=2,
                short_name="D2",
                name="Comparability (max 2 stars)",
                judgement_function=_nos_domain_judgement(2),
                questions=[
                    Question(
                        code="C1",
                        index=2.1,
                        question="Comparability 1: Comparability of cases and controls on the basis of design or analysis (1 star for most important confounder; 2 stars if additional factor controlled)",
                        allowed_answers=STAR_0_2,
                    ),
                ],
            ),
            Domain(
                index=3,
                short_name="D3",
                name="Exposure (Case-Control, max 3 stars)",
                judgement_function=_nos_domain_judgement(3),
                questions=[
                    Question(
                        code="E1",
                        index=3.1,
                        question="Exposure 1: Ascertainment of exposure (1 star if secure record or structured interview blinded to case/control status)",
                        allowed_answers=STAR_0_1,
                    ),
                    Question(
                        code="E2",
                        index=3.2,
                        question="Exposure 2: Same method of ascertainment for cases and controls (1 star if Yes)",
                        allowed_answers=STAR_0_1,
                    ),
                    Question(
                        code="E3",
                        index=3.3,
                        question="Exposure 3: Non-response rate (1 star if same rate for both groups)",
                        allowed_answers=STAR_0_1,
                    ),
                ],
            ),
        ],
    )


def get_nos_cross_sectional_framework() -> Framework:
    """Adapted Newcastle-Ottawa Scale (NOS) for Cross-Sectional Studies."""
    return Framework(
        tool_id="nos_cross_sectional",
        name="Newcastle-Ottawa Scale (NOS Adapted) — Cross-Sectional Studies",
        version="Adapted Cross-Sectional Scale",
        robvis_tool="Generic",
        study_design="Observational Cross-Sectional Study",
        citation="Modesti PA, et al. Panethnic Differences in Blood Pressure in Europe (Adapted Newcastle-Ottawa Scale for Cross-Sectional Studies). PLoS One 2016.",
        overall_judgement_function=_nos_overall,
        domains=[
            Domain(
                index=1,
                short_name="D1",
                name="Selection (Cross-Sectional, max 4 stars)",
                judgement_function=_nos_domain_judgement(4),
                questions=[
                    Question(
                        code="S1",
                        index=1.1,
                        question="Selection 1: Representativeness of the sample (1 star if truly/somewhat representative of target population)",
                        allowed_answers=STAR_0_1,
                    ),
                    Question(
                        code="S2",
                        index=1.2,
                        question="Selection 2: Sample size (1 star if justified and satisfactory)",
                        allowed_answers=STAR_0_1,
                    ),
                    Question(
                        code="S3",
                        index=1.3,
                        question="Selection 3: Non-respondents (1 star if comparability between respondents and non-respondents established and response rate satisfactory)",
                        allowed_answers=STAR_0_1,
                    ),
                    Question(
                        code="S4",
                        index=1.4,
                        question="Selection 4: Ascertainment of the exposure/risk factor (1 star if validated measurement tool)",
                        allowed_answers=STAR_0_1,
                    ),
                ],
            ),
            Domain(
                index=2,
                short_name="D2",
                name="Comparability (max 2 stars)",
                judgement_function=_nos_domain_judgement(2),
                questions=[
                    Question(
                        code="C1",
                        index=2.1,
                        question="Comparability 1: Subjects in different outcome groups are comparable based on design or analysis (1 star for primary confounder; 2 stars if additional confounders controlled)",
                        allowed_answers=STAR_0_2,
                    ),
                ],
            ),
            Domain(
                index=3,
                short_name="D3",
                name="Outcome (Cross-Sectional, max 3 stars)",
                judgement_function=_nos_domain_judgement(3),
                questions=[
                    Question(
                        code="O1",
                        index=3.1,
                        question="Outcome 1: Assessment of outcome (1 star if independent blind assessment or record linkage; 0 stars if self-report only)",
                        allowed_answers=STAR_0_1,
                    ),
                    Question(
                        code="O2",
                        index=3.2,
                        question="Outcome 2: Statistical test used to analyze the data is clearly described, appropriate, and reports confidence intervals/p-values (1 star if Yes)",
                        allowed_answers=STAR_0_1,
                    ),
                ],
            ),
        ],
    )
