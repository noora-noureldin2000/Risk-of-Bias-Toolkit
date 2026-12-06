from dataclasses import dataclass
from typing import Optional

from rob_toolkit.frameworks.registry import get_framework, normalize_tool_id
from rob_toolkit.types import Framework


@dataclass(frozen=True)
class ToolRecommendation:
    design_key: str
    design_label: str
    recommended_tool_id: str
    alternative_tool_ids: tuple[str, ...]
    rationale: str
    source_basis: str


DESIGN_RULES: list[ToolRecommendation] = [
    ToolRecommendation(
        design_key="randomized_cluster",
        design_label="Cluster-Randomized Controlled Trial (including stepped-wedge)",
        recommended_tool_id="rob2_cluster",
        alternative_tool_ids=("rob2", "rob1"),
        rationale=(
            "Cluster-randomized trials require RoB 2 with Domain 1b to evaluate bias "
            "arising from timing of identification and recruitment of individual participants within clusters."
        ),
        source_basis="riskofbias.info (RoB 2 Cluster Extension) & RoB 2.0 Guidance 2019",
    ),
    ToolRecommendation(
        design_key="randomized_crossover",
        design_label="Randomized Crossover Trial",
        recommended_tool_id="rob2_crossover",
        alternative_tool_ids=("rob2", "rob1"),
        rationale=(
            "Crossover trials require RoB 2 with Domain S to evaluate period effects, "
            "carryover effects, and adequacy of washout intervals."
        ),
        source_basis="riskofbias.info (RoB 2 Crossover Extension) & RoB 2.0 Guidance 2019",
    ),
    ToolRecommendation(
        design_key="randomized_parallel",
        design_label="Randomized Controlled Trial (Parallel-group / Individually Randomized)",
        recommended_tool_id="rob2",
        alternative_tool_ids=("rob2_adhering", "rob1"),
        rationale=(
            "RoB 2 is the Cochrane gold-standard domain-based tool for randomized trials, "
            "assessing 5 mandatory domains with signaling-question algorithms."
        ),
        source_basis="riskofbias.info, RoB 2.0 Guidance (2019), Mayo Clinic Guide, OtterSR",
    ),
    ToolRecommendation(
        design_key="non_randomized_intervention",
        design_label="Non-Randomized Study of Interventions (NRSI / Controlled Before-After / Interrupted Time Series)",
        recommended_tool_id="robins_i",
        alternative_tool_ids=("jbi_quasi_experimental", "nos_cohort"),
        rationale=(
            "ROBINS-I evaluates non-randomized studies comparing health effects of two or more "
            "interventions against a hypothetical target randomized trial across 7 domains."
        ),
        source_basis="riskofbias.info (ROBINS-I), Mayo Clinic Guide, OtterSR",
    ),
    ToolRecommendation(
        design_key="quasi_experimental",
        design_label="Quasi-Experimental / Single-Arm Pre-Post Study",
        recommended_tool_id="jbi_quasi_experimental",
        alternative_tool_ids=("robins_i",),
        rationale=(
            "JBI Quasi-Experimental Checklist is tailored for quasi-experimental and pre-post "
            "intervention studies (use ROBINS-I if comparing two or more interventions)."
        ),
        source_basis="Mayo Clinic Critical Appraisal Guide & OtterSR",
    ),
    ToolRecommendation(
        design_key="observational_exposure",
        design_label="Observational Study of Exposures (Environmental / Occupational / Dietary / Behavioral)",
        recommended_tool_id="robins_e",
        alternative_tool_ids=("nos_cohort", "nos_case_control"),
        rationale=(
            "ROBINS-E is designed for non-randomized follow-up studies assessing causal effects "
            "of exposures rather than assigned interventions."
        ),
        source_basis="riskofbias.info (ROBINS-E)",
    ),
    ToolRecommendation(
        design_key="observational_cohort",
        design_label="Observational Cohort Study (Prospective or Retrospective)",
        recommended_tool_id="nos_cohort",
        alternative_tool_ids=("robins_e", "robins_i"),
        rationale=(
            "Newcastle-Ottawa Scale (NOS) for Cohort Studies evaluates Selection, Comparability, "
            "and Outcome (use ROBINS-E for causal exposure synthesis or ROBINS-I for intervention cohorts)."
        ),
        source_basis="Mayo Clinic Critical Appraisal Guide & OtterSR",
    ),
    ToolRecommendation(
        design_key="observational_case_control",
        design_label="Observational Case-Control Study",
        recommended_tool_id="nos_case_control",
        alternative_tool_ids=("robins_e",),
        rationale=(
            "Newcastle-Ottawa Scale (NOS) for Case-Control Studies evaluates Case/Control Selection, "
            "Comparability, and Exposure Ascertainment."
        ),
        source_basis="Mayo Clinic Critical Appraisal Guide & OtterSR",
    ),
    ToolRecommendation(
        design_key="observational_cross_sectional",
        design_label="Observational Cross-Sectional / Prevalence Study",
        recommended_tool_id="nos_cross_sectional",
        alternative_tool_ids=("jbi_cross_sectional",),
        rationale=(
            "Adapted Newcastle-Ottawa Scale (or JBI Analytical Cross-Sectional Checklist) evaluates "
            "sample representativeness, confounding, and outcome assessment in cross-sectional designs."
        ),
        source_basis="Mayo Clinic Critical Appraisal Guide & OtterSR",
    ),
    ToolRecommendation(
        design_key="diagnostic_accuracy",
        design_label="Diagnostic Test Accuracy (DTA) Study",
        recommended_tool_id="quadas_3",
        alternative_tool_ids=("quadas_2",),
        rationale=(
            "QUADAS-3 (2026) and QUADAS-2 are the standard tools for diagnostic accuracy studies, "
            "evaluating Participants/Selection, Index Test, Target Condition/Reference Standard, and Analysis/Flow & Timing."
        ),
        source_basis="riskofbias.info / Bristol QUADAS-3 (2026), Mayo Clinic Guide, OtterSR",
    ),
    ToolRecommendation(
        design_key="prognostic",
        design_label="Prognostic Factor / Prediction Model Study",
        recommended_tool_id="quips",
        alternative_tool_ids=("nos_cohort",),
        rationale=(
            "QUIPS evaluates risk of bias in prognostic factor studies across 6 domains: "
            "Participation, Attrition, Prognostic Factor, Outcome, Confounding, and Analysis/Reporting."
        ),
        source_basis="robvis / Hayden et al. (2013)",
    ),
    ToolRecommendation(
        design_key="systematic_review",
        design_label="Systematic Review / Meta-Analysis / Umbrella Review",
        recommended_tool_id="amstar_2",
        alternative_tool_ids=("robis",),
        rationale=(
            "AMSTAR 2 (16 items, 7 critical domains) and ROBIS (4 bias domains) are the standard "
            "appraisal and risk-of-bias tools for systematic reviews."
        ),
        source_basis="Mayo Clinic Critical Appraisal Guide & OtterSR",
    ),
    ToolRecommendation(
        design_key="qualitative",
        design_label="Qualitative Research Study",
        recommended_tool_id="jbi_qualitative",
        alternative_tool_ids=(),
        rationale=(
            "JBI Critical Appraisal Checklist for Qualitative Research evaluates philosophical, "
            "methodological, analytical, and ethical congruity."
        ),
        source_basis="Mayo Clinic Critical Appraisal Guide & OtterSR",
    ),
]

_KEYWORD_MAP: list[tuple[tuple[str, ...], str]] = [
    (("cluster", "stepped-wedge", "stepped wedge", "crt"), "randomized_cluster"),
    (("crossover", "cross-over"), "randomized_crossover"),
    (("rct", "randomized controlled", "randomised controlled", "randomized trial", "randomised trial", "parallel-group", "parallel group", "clinical trial"), "randomized_parallel"),
    (("non-randomized", "non-randomised", "nrsi", "non randomized", "controlled before", "interrupted time series", "comparative effectiveness"), "non_randomized_intervention"),
    (("quasi-experimental", "quasi experimental", "pre-post", "before-after", "before and after", "single-arm"), "quasi_experimental"),
    (("exposure", "environmental", "occupational", "dietary", "pollutant", "robins-e"), "observational_exposure"),
    (("case-control", "case control"), "observational_case_control"),
    (("cross-sectional", "cross sectional", "prevalence"), "observational_cross_sectional"),
    (("cohort", "longitudinal", "prospective observational", "retrospective observational", "observational"), "observational_cohort"),
    (("diagnostic", "dta", "sensitivity and specificity", "accuracy study", "index test", "roc", "quadas"), "diagnostic_accuracy"),
    (("prognostic", "prognosis", "predictor", "quips"), "prognostic"),
    (("systematic review", "meta-analysis", "meta analysis", "umbrella review", "scoping review", "amstar", "robis"), "systematic_review"),
    (("qualitative", "phenomenology", "ethnography", "grounded theory", "thematic analysis"), "qualitative"),
]


def list_supported_designs() -> list[ToolRecommendation]:
    return list(DESIGN_RULES)


def pick_tool_for_design(
    study_design: str,
    prefer_tool: Optional[str] = None,
) -> tuple[ToolRecommendation, Framework]:
    """Select the appropriate Risk of Bias tool given a study design string.

    If ``prefer_tool`` is explicitly specified (not 'auto'), returns that framework
    alongside the closest matching design recommendation for metadata/rationale.
    """
    if prefer_tool and prefer_tool.lower() != "auto":
        canonical = normalize_tool_id(prefer_tool)
        fw = get_framework(canonical)
        matched_rec = next(
            (r for r in DESIGN_RULES if r.recommended_tool_id == canonical or canonical in r.alternative_tool_ids),
            ToolRecommendation(
                design_key="custom",
                design_label=study_design or fw.study_design,
                recommended_tool_id=canonical,
                alternative_tool_ids=(),
                rationale=f"User explicitly selected {fw.name}.",
                source_basis="Explicit user selection",
            ),
        )
        return matched_rec, fw

    norm = (study_design or "").strip().lower()
    if not norm:
        rec = DESIGN_RULES[2]  # default RCT RoB 2
        return rec, get_framework(rec.recommended_tool_id)

    # Exact design_key match first
    for rec in DESIGN_RULES:
        if norm == rec.design_key:
            return rec, get_framework(rec.recommended_tool_id)

    # Keyword matching in priority order (specific variants before generic RCT/cohort)
    for keywords, design_key in _KEYWORD_MAP:
        if any(kw in norm for kw in keywords):
            rec = next(r for r in DESIGN_RULES if r.design_key == design_key)
            return rec, get_framework(rec.recommended_tool_id)

    # Fallback: if user said "observational" without subtype, default to cohort NOS
    if "observational" in norm:
        rec = next(r for r in DESIGN_RULES if r.design_key == "observational_cohort")
        return rec, get_framework(rec.recommended_tool_id)

    raise ValueError(
        f"Could not map study design '{study_design}' to a Risk of Bias tool. "
        "Supported designs include: RCT, cluster RCT, crossover RCT, non-randomized intervention, "
        "quasi-experimental, exposure study, cohort, case-control, cross-sectional, "
        "diagnostic accuracy, prognostic, systematic review, qualitative."
    )
