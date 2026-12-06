import copy

from rob_toolkit.types import Domain, Framework, Question

STD_ANSWERS = [
    "Yes",
    "Probably Yes",
    "Probably No",
    "No",
    "No Information",
    "Not Applicable",
]

DIRECTION_ANSWERS = [
    "NA",
    "Favours experimental",
    "Favours comparator",
    "Towards null",
    "Away from null",
    "Unpredictable",
]

YES = {"Yes", "Probably Yes"}
NO = {"No", "Probably No"}
NI = {"No Information"}
NA = {"Not Applicable"}
YES_OR_NI = YES | NI
NO_OR_NI = NO | NI


def _ans(domain: Domain, code: str) -> str | None:
    for q in domain.questions:
        if q.code == code:
            return q.effective_answer
    return None


# ---------------------------------------------------------------------------
# Domain 1: Randomization process (Table 4, RoB 2.0 Guidance 2019)
# ---------------------------------------------------------------------------
def _d1_judgement(domain: Domain) -> str | None:
    q1 = _ans(domain, "1.1")
    q2 = _ans(domain, "1.2")
    q3 = _ans(domain, "1.3")
    if None in (q1, q2, q3):
        return None
    if q2 in NO:
        return "High"
    if q2 in NI:
        return "High" if q3 in YES else "Some concerns"
    if q2 in YES:
        if q1 in NO:
            return "Some concerns"
        if q3 in YES:
            return "Some concerns"
        return "Low"
    return None


def _make_d1() -> Domain:
    return Domain(
        index=1,
        short_name="D1",
        name="Bias arising from the randomization process",
        judgement_function=_d1_judgement,
        questions=[
            Question(
                code="1.1",
                index=1.1,
                question="Question 1.1: Was the allocation sequence random?",
                guidance="Yes if computer-generated random numbers, random table, minimization with random element, etc. No if alternation, dates, record numbers.",
                allowed_answers=STD_ANSWERS,
            ),
            Question(
                code="1.2",
                index=1.2,
                question="Question 1.2: Was the allocation sequence concealed until participants were enrolled and assigned to interventions?",
                guidance="Yes if central/remote randomization, pharmacy-controlled, or sequentially numbered opaque sealed tamper-proof envelopes.",
                allowed_answers=STD_ANSWERS,
            ),
            Question(
                code="1.3",
                index=1.3,
                question="Question 1.3: Did baseline differences between intervention groups suggest a problem with the randomization process?",
                guidance="No if differences are compatible with chance. Yes if substantial group size mismatch, excess significant differences, or key prognostic imbalance.",
                allowed_answers=STD_ANSWERS,
            ),
            Question(
                code="1.dir",
                index=1.9,
                is_required=False,
                question="Optional: What is the predicted direction of bias arising from the randomization process?",
                allowed_answers=DIRECTION_ANSWERS,
            ),
        ],
    )


# ---------------------------------------------------------------------------
# Domain 1b (Cluster-Randomized Trials): Identification/recruitment bias
# ---------------------------------------------------------------------------
def _d1b_judgement(domain: Domain) -> str | None:
    q1 = _ans(domain, "1b.1")
    q2 = _ans(domain, "1b.2")
    q3 = _ans(domain, "1b.3")
    if q1 is None:
        return None
    if q1 in YES:
        return "Low"
    if q2 in NO:
        return "Low"
    if q3 in YES:
        return "High"
    if q2 in NI and q3 in NO_OR_NI:
        return "Some concerns"
    if q2 in YES:
        return "High" if q3 in YES_OR_NI else "Some concerns"
    return "Some concerns"


def _make_d1b() -> Domain:
    return Domain(
        index=2,
        short_name="D1b",
        name="Bias arising from identification or recruitment of individual participants within clusters",
        judgement_function=_d1b_judgement,
        questions=[
            Question(
                code="1b.1",
                index=1.51,
                question="Question 1b.1: Were all the individual participants identified and recruited (if appropriate) before randomization of clusters?",
                allowed_answers=STD_ANSWERS,
            ),
            Question(
                code="1b.2",
                index=1.52,
                question="Question 1b.2: If N/PN/NI to 1b.1: Is it likely that selection of individual participants was affected by knowledge of the intervention assigned to the cluster?",
                allowed_answers=STD_ANSWERS,
            ),
            Question(
                code="1b.3",
                index=1.53,
                question="Question 1b.3: Were there baseline imbalances that suggest differential identification or recruitment of individual participants between arms?",
                allowed_answers=STD_ANSWERS,
            ),
        ],
    )


# ---------------------------------------------------------------------------
# Domain 2a: Deviations from intended interventions (Effect of assignment / ITT)
# Table 6, RoB 2.0 Guidance 2019
# ---------------------------------------------------------------------------
def _d2_assignment_judgement(domain: Domain) -> str | None:
    q1 = _ans(domain, "2.1")
    q2 = _ans(domain, "2.2")
    q3 = _ans(domain, "2.3")
    q4 = _ans(domain, "2.4")
    q5 = _ans(domain, "2.5")
    q6 = _ans(domain, "2.6")
    q7 = _ans(domain, "2.7")
    if None in (q1, q2, q6):
        return None

    # Part 1 (2.1 - 2.5)
    if q1 in NO and q2 in NO:
        part1 = "Low"
    else:
        if q3 is None:
            return None
        if q3 in NO:
            part1 = "Low"
        elif q3 in NI:
            part1 = "Some concerns"
        elif q3 in YES:
            if q4 is None:
                return None
            if q4 in NO:
                part1 = "Some concerns"
            else:
                if q5 is None:
                    return None
                part1 = "Some concerns" if q5 in YES else "High"
        else:
            return None

    # Part 2 (2.6 - 2.7)
    if q6 in YES:
        part2 = "Low"
    else:
        if q7 is None:
            return None
        part2 = "Some concerns" if q7 in NO else "High"

    if part1 == "High" or part2 == "High":
        return "High"
    if part1 == "Low" and part2 == "Low":
        return "Low"
    return "Some concerns"


def _make_d2_assignment(index: int = 2) -> Domain:
    return Domain(
        index=index,
        short_name="D2",
        name="Bias due to deviations from intended interventions",
        judgement_function=_d2_assignment_judgement,
        questions=[
            Question(
                code="2.1",
                index=2.1,
                question="Question 2.1: Were participants aware of their assigned intervention during the trial?",
                allowed_answers=STD_ANSWERS,
            ),
            Question(
                code="2.2",
                index=2.2,
                question="Question 2.2: Were carers and people delivering the interventions aware of participants' assigned intervention during the trial?",
                allowed_answers=STD_ANSWERS,
            ),
            Question(
                code="2.3",
                index=2.3,
                question="Question 2.3: If Y/PY/NI to 2.1 or 2.2: Were there deviations from the intended intervention that arose because of the trial context?",
                guidance="Trial context means deviations inconsistent with protocol caused by recruitment/trial awareness rather than normal clinical care.",
                allowed_answers=STD_ANSWERS,
            ),
            Question(
                code="2.4",
                index=2.4,
                question="Question 2.4: If Y/PY to 2.3: Were these deviations likely to have affected the outcome?",
                allowed_answers=STD_ANSWERS,
            ),
            Question(
                code="2.5",
                index=2.5,
                question="Question 2.5: If Y/PY/NI to 2.4: Were these deviations from intended intervention balanced between groups?",
                allowed_answers=STD_ANSWERS,
            ),
            Question(
                code="2.6",
                index=2.6,
                question="Question 2.6: Was an appropriate analysis used to estimate the effect of assignment to intervention?",
                guidance="ITT or modified ITT (excluding missing outcome data) = Yes. Naive per-protocol or as-treated = No.",
                allowed_answers=STD_ANSWERS,
            ),
            Question(
                code="2.7",
                index=2.7,
                question="Question 2.7: If N/PN/NI to 2.6: Was there potential for a substantial impact (on the result) of the failure to analyse participants in the group to which they were randomized?",
                allowed_answers=STD_ANSWERS,
            ),
            Question(
                code="2.dir",
                index=2.9,
                is_required=False,
                question="Optional: What is the predicted direction of bias due to deviations from intended interventions?",
                allowed_answers=DIRECTION_ANSWERS,
            ),
        ],
    )


# ---------------------------------------------------------------------------
# Domain 2b: Deviations from intended interventions (Effect of adhering / PP)
# Table 8, RoB 2.0 Guidance 2019
# ---------------------------------------------------------------------------
def _d2_adhering_judgement(domain: Domain) -> str | None:
    q1 = _ans(domain, "2.1")
    q2 = _ans(domain, "2.2")
    q3 = _ans(domain, "2.3")
    q4 = _ans(domain, "2.4")
    q5 = _ans(domain, "2.5")
    q6 = _ans(domain, "2.6")
    if None in (q1, q2):
        return None

    aware = not (q1 in NO and q2 in NO)
    q3_bad = aware and (q3 in NO_OR_NI)
    q4_bad = q4 in YES_OR_NI
    q5_bad = q5 in YES_OR_NI

    if not q3_bad and not q4_bad and not q5_bad:
        return "Low"
    if q6 in YES:
        return "Some concerns"
    return "High"


def _make_d2_adhering(index: int = 2) -> Domain:
    return Domain(
        index=index,
        short_name="D2",
        name="Bias due to deviations from intended interventions",
        judgement_function=_d2_adhering_judgement,
        questions=[
            Question(
                code="2.1",
                index=2.1,
                question="Question 2.1: Were participants aware of their assigned intervention during the trial?",
                allowed_answers=STD_ANSWERS,
            ),
            Question(
                code="2.2",
                index=2.2,
                question="Question 2.2: Were carers and people delivering the interventions aware of participants' assigned intervention during the trial?",
                allowed_answers=STD_ANSWERS,
            ),
            Question(
                code="2.3",
                index=2.3,
                question="Question 2.3: [If applicable] If Y/PY/NI to 2.1 or 2.2: Were important non-protocol interventions balanced across intervention groups?",
                allowed_answers=STD_ANSWERS,
            ),
            Question(
                code="2.4",
                index=2.4,
                question="Question 2.4: [If applicable] Were there failures in implementing the intervention that could have affected the outcome?",
                allowed_answers=STD_ANSWERS,
            ),
            Question(
                code="2.5",
                index=2.5,
                question="Question 2.5: [If applicable] Was there non-adherence to the assigned intervention regimen that could have affected participants' outcomes?",
                allowed_answers=STD_ANSWERS,
            ),
            Question(
                code="2.6",
                index=2.6,
                question="Question 2.6: If N/PN/NI to 2.3, or Y/PY/NI to 2.4 or 2.5: Was an appropriate analysis used to estimate the effect of adhering to intervention?",
                guidance="Instrumental variable or inverse probability weighting = Yes. Naive ITT, naive per-protocol, or as-treated = No.",
                allowed_answers=STD_ANSWERS,
            ),
            Question(
                code="2.dir",
                index=2.9,
                is_required=False,
                question="Optional: What is the predicted direction of bias due to deviations from intended interventions?",
                allowed_answers=DIRECTION_ANSWERS,
            ),
        ],
    )


# ---------------------------------------------------------------------------
# Domain S (Crossover Trials): Period and carryover effects
# ---------------------------------------------------------------------------
def _ds_crossover_judgement(domain: Domain) -> str | None:
    q1 = _ans(domain, "S.1")
    q2 = _ans(domain, "S.2")
    q3 = _ans(domain, "S.3")
    if None in (q1, q2, q3):
        return None
    if q1 in YES and q2 in NO and q3 in NO:
        return "Low"
    if q2 in YES or q3 in YES:
        return "High"
    return "Some concerns"


def _make_ds_crossover(index: int = 2) -> Domain:
    return Domain(
        index=index,
        short_name="DS",
        name="Bias arising from period and carryover effects",
        judgement_function=_ds_crossover_judgement,
        questions=[
            Question(
                code="S.1",
                index=1.51,
                question="Question S.1: Was the number of participants allocated to each of the two sequences equal or nearly equal (or accounted for in analysis)?",
                allowed_answers=STD_ANSWERS,
            ),
            Question(
                code="S.2",
                index=1.52,
                question="Question S.2: Was there sufficient time for any carryover effects to have disappeared before outcome assessment in the second period (adequate washout)? (Answer No if adequate washout; Yes if carryover risk remains)",
                guidance="Answer Yes if carryover risk was NOT adequately prevented/washed out; No if washout was clearly sufficient or carryover impossible.",
                allowed_answers=STD_ANSWERS,
            ),
            Question(
                code="S.3",
                index=1.53,
                question="Question S.3: Was there selective reporting of first-period data only because of suspected carryover or period effects?",
                allowed_answers=STD_ANSWERS,
            ),
        ],
    )


# ---------------------------------------------------------------------------
# Domain 3: Missing outcome data (Table 10, RoB 2.0 Guidance 2019)
# ---------------------------------------------------------------------------
def _d3_judgement(domain: Domain) -> str | None:
    q1 = _ans(domain, "3.1")
    q2 = _ans(domain, "3.2")
    q3 = _ans(domain, "3.3")
    q4 = _ans(domain, "3.4")
    if q1 is None:
        return None
    if q1 in YES:
        return "Low"
    if q2 is None:
        return None
    if q2 in YES:
        return "Low"
    if q3 is None:
        return None
    if q3 in NO:
        return "Low"
    if q4 is None:
        return None
    if q4 in NO:
        return "Some concerns"
    return "High"


def _make_d3(index: int = 3) -> Domain:
    return Domain(
        index=index,
        short_name="D3",
        name="Bias due to missing outcome data",
        judgement_function=_d3_judgement,
        questions=[
            Question(
                code="3.1",
                index=3.1,
                question="Question 3.1: Were data for this outcome available for all, or nearly all, participants randomized?",
                guidance="For continuous outcomes >=95% often sufficient; for dichotomous, compare missing count vs event count. Imputed data count as missing.",
                allowed_answers=STD_ANSWERS,
            ),
            Question(
                code="3.2",
                index=3.2,
                question="Question 3.2: If N/PN/NI to 3.1: Is there evidence that the result was not biased by missing outcome data?",
                guidance="Yes only if bias-correcting analysis or sensitivity analyses confirm robustness; LOCF alone is not sufficient.",
                allowed_answers=STD_ANSWERS,
            ),
            Question(
                code="3.3",
                index=3.3,
                question="Question 3.3: If N/PN to 3.2: Could missingness in the outcome depend on its true value?",
                allowed_answers=STD_ANSWERS,
            ),
            Question(
                code="3.4",
                index=3.4,
                question="Question 3.4: If Y/PY/NI to 3.3: Is it likely that missingness in the outcome depended on its true value?",
                guidance="Yes if proportions or reasons for missingness differ across groups, or withdrawal is linked to clinical status/toxicity.",
                allowed_answers=STD_ANSWERS,
            ),
            Question(
                code="3.dir",
                index=3.9,
                is_required=False,
                question="Optional: What is the predicted direction of bias due to missing outcome data?",
                allowed_answers=DIRECTION_ANSWERS,
            ),
        ],
    )


# ---------------------------------------------------------------------------
# Domain 4: Measurement of the outcome (Table 12, RoB 2.0 Guidance 2019)
# ---------------------------------------------------------------------------
def _d4_judgement(domain: Domain) -> str | None:
    q1 = _ans(domain, "4.1")
    q2 = _ans(domain, "4.2")
    q3 = _ans(domain, "4.3")
    q4 = _ans(domain, "4.4")
    q5 = _ans(domain, "4.5")
    if None in (q1, q2):
        return None
    if q1 in YES or q2 in YES:
        return "High"
    if q3 is None:
        return None
    if q2 in NO:
        if q3 in NO:
            return "Low"
        if q4 is None:
            return None
        if q4 in NO:
            return "Low"
        if q5 is None:
            return None
        return "Some concerns" if q5 in NO else "High"
    # q2 in NI
    if q3 in NO:
        return "Some concerns"
    if q4 is None:
        return None
    if q4 in NO:
        return "Some concerns"
    if q5 is None:
        return None
    return "Some concerns" if q5 in NO else "High"


def _make_d4(index: int = 4) -> Domain:
    return Domain(
        index=index,
        short_name="D4",
        name="Bias in measurement of the outcome",
        judgement_function=_d4_judgement,
        questions=[
            Question(
                code="4.1",
                index=4.1,
                question="Question 4.1: Was the method of measuring the outcome inappropriate?",
                allowed_answers=STD_ANSWERS,
            ),
            Question(
                code="4.2",
                index=4.2,
                question="Question 4.2: Could measurement or ascertainment of the outcome have differed between intervention groups?",
                allowed_answers=STD_ANSWERS,
            ),
            Question(
                code="4.3",
                index=4.3,
                question="Question 4.3: If N/PN/NI to 4.1 and 4.2: Were outcome assessors aware of the intervention received by study participants?",
                guidance="For participant-reported outcomes, the participant IS the outcome assessor.",
                allowed_answers=STD_ANSWERS,
            ),
            Question(
                code="4.4",
                index=4.4,
                question="Question 4.4: If Y/PY/NI to 4.3: Could assessment of the outcome have been influenced by knowledge of intervention received?",
                guidance="No for objective outcomes like all-cause mortality; Yes for subjective/patient-reported outcomes.",
                allowed_answers=STD_ANSWERS,
            ),
            Question(
                code="4.5",
                index=4.5,
                question="Question 4.5: If Y/PY/NI to 4.4: Is it likely that assessment of the outcome was influenced by knowledge of intervention received?",
                allowed_answers=STD_ANSWERS,
            ),
            Question(
                code="4.dir",
                index=4.9,
                is_required=False,
                question="Optional: What is the predicted direction of bias in measurement of the outcome?",
                allowed_answers=DIRECTION_ANSWERS,
            ),
        ],
    )


# ---------------------------------------------------------------------------
# Domain 5: Selection of the reported result (Table 14, RoB 2.0 Guidance 2019)
# ---------------------------------------------------------------------------
def _d5_judgement(domain: Domain) -> str | None:
    q1 = _ans(domain, "5.1")
    q2 = _ans(domain, "5.2")
    q3 = _ans(domain, "5.3")
    if None in (q1, q2, q3):
        return None
    if q2 in YES or q3 in YES:
        return "High"
    if q2 in NO and q3 in NO:
        return "Low" if q1 in YES else "Some concerns"
    return "Some concerns"


def _make_d5(index: int = 5) -> Domain:
    return Domain(
        index=index,
        short_name="D5",
        name="Bias in selection of the reported result",
        judgement_function=_d5_judgement,
        questions=[
            Question(
                code="5.1",
                index=5.1,
                question="Question 5.1: Were the data that produced this result analysed in accordance with a pre-specified analysis plan that was finalized before unblinded outcome data were available for analysis?",
                allowed_answers=STD_ANSWERS,
            ),
            Question(
                code="5.2",
                index=5.2,
                question="Question 5.2: Is the numerical result being assessed likely to have been selected, on the basis of the results, from multiple eligible outcome measurements (e.g. scales, definitions, time points) within the outcome domain?",
                allowed_answers=STD_ANSWERS,
            ),
            Question(
                code="5.3",
                index=5.3,
                question="Question 5.3: Is the numerical result being assessed likely to have been selected, on the basis of the results, from multiple eligible analyses of the data?",
                allowed_answers=STD_ANSWERS,
            ),
            Question(
                code="5.dir",
                index=5.9,
                is_required=False,
                question="Optional: What is the predicted direction of bias in selection of the reported result?",
                allowed_answers=DIRECTION_ANSWERS,
            ),
        ],
    )


def rob2_overall_judgement(framework: Framework) -> str | None:
    """Table 1 of RoB 2.0 Guidance (2019):
    - Low: Low in all domains
    - High: High in >=1 domain (or Some concerns across multiple domains that substantially lowers confidence)
    - Some concerns: Some concerns in >=1 domain, no High
    """
    judgements = [
        d.judgement
        for d in framework.domains
        if not d.is_overall and d.name.lower() != "overall"
    ]
    if not judgements or any(j is None for j in judgements):
        return None
    lowered = [j.lower() for j in judgements if j is not None]
    if any(j == "high" for j in lowered):
        return "High"
    some_count = sum(1 for j in lowered if j == "some concerns")
    if some_count >= 3:
        # Per Table 1: multiple domains with some concerns may lower confidence substantially; flag or keep explicit override
        if framework.explicit_overall_judgement:
            return framework.explicit_overall_judgement
    if some_count >= 1:
        return "Some concerns"
    return "Low"


def get_rob2_framework(effect_of_interest: str = "assignment") -> Framework:
    """Official Cochrane RoB 2.0 framework for individually randomized parallel-group trials."""
    d2 = (
        _make_d2_adhering(index=2)
        if effect_of_interest == "adhering"
        else _make_d2_assignment(index=2)
    )
    return Framework(
        tool_id="rob2" if effect_of_interest != "adhering" else "rob2_adhering",
        name=(
            "Cochrane RoB 2.0 (Randomized Parallel Trials — Effect of Adhering)"
            if effect_of_interest == "adhering"
            else "Cochrane RoB 2.0 (Randomized Parallel Trials — Effect of Assignment / ITT)"
        ),
        version="2019 (22 August 2019)",
        robvis_tool="ROB2",
        study_design="Randomized Controlled Trial (Parallel-group)",
        effect_of_interest=effect_of_interest,
        citation="Sterne JAC, Savović J, Page MJ, et al. RoB 2: a revised tool for assessing risk of bias in randomised trials. BMJ 2019; 366: l4898.",
        overall_judgement_function=rob2_overall_judgement,
        domains=[
            _make_d1(),
            d2,
            _make_d3(index=3),
            _make_d4(index=4),
            _make_d5(index=5),
        ],
    )


def get_rob2_cluster_framework(effect_of_interest: str = "assignment") -> Framework:
    """Cochrane RoB 2.0 extension for cluster-randomized parallel-group trials (includes Domain 1b)."""
    d2 = (
        _make_d2_adhering(index=3)
        if effect_of_interest == "adhering"
        else _make_d2_assignment(index=3)
    )
    return Framework(
        tool_id="rob2_cluster",
        name="Cochrane RoB 2.0 (Cluster-Randomized Trials)",
        version="2021 Cluster Extension",
        robvis_tool="ROB2-Cluster",
        study_design="Cluster-Randomized Controlled Trial",
        effect_of_interest=effect_of_interest,
        citation="Eldridge S, Campbell MK, Campbell MJ, et al. Revised Cochrane risk of bias tool for randomized trials (RoB 2): additional considerations for cluster-randomized trials.",
        overall_judgement_function=rob2_overall_judgement,
        domains=[
            _make_d1(),
            _make_d1b(),
            d2,
            _make_d3(index=4),
            _make_d4(index=5),
            _make_d5(index=6),
        ],
    )


def get_rob2_crossover_framework(effect_of_interest: str = "assignment") -> Framework:
    """Cochrane RoB 2.0 extension for individually randomized crossover trials (includes Domain S)."""
    d2 = (
        _make_d2_adhering(index=3)
        if effect_of_interest == "adhering"
        else _make_d2_assignment(index=3)
    )
    return Framework(
        tool_id="rob2_crossover",
        name="Cochrane RoB 2.0 (Randomized Crossover Trials)",
        version="2021 Crossover Extension",
        robvis_tool="Generic",
        study_design="Randomized Crossover Trial",
        effect_of_interest=effect_of_interest,
        citation="Higgins JPT, Li T, Sterne JAC. Revised Cochrane risk of bias tool for randomized trials (RoB 2): additional considerations for crossover trials.",
        overall_judgement_function=rob2_overall_judgement,
        domains=[
            _make_d1(),
            _make_ds_crossover(index=2),
            d2,
            _make_d3(index=4),
            _make_d4(index=5),
            _make_d5(index=6),
        ],
    )
