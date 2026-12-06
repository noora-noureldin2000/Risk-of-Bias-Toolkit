from rob_toolkit.types import Domain, Framework, Question

ROB1_ANSWERS = ["Low", "High", "Unclear"]


def _single_item_judgement(domain: Domain) -> str | None:
    if not domain.questions:
        return None
    ans = domain.questions[0].effective_answer
    return ans if ans in ROB1_ANSWERS else None


def _rob1_overall(framework: Framework) -> str | None:
    judgements = [d.judgement for d in framework.domains if not d.is_overall]
    if not judgements or any(j is None for j in judgements):
        return None
    if any(j == "High" for j in judgements):
        return "High"
    if any(j == "Unclear" for j in judgements):
        return "Unclear"
    return "Low"


def get_rob1_framework() -> Framework:
    """Cochrane Collaboration modified tool for assessing risk of bias for RCTs (Appendix D / appd-fm1.pdf)."""
    items = [
        (
            "D1",
            "Random sequence generation (Selection bias)",
            "1.1",
            "Random sequence generation: Described the method used to generate the allocation sequence in sufficient detail to allow an assessment of whether it should produce comparable groups.",
        ),
        (
            "D2",
            "Allocation concealment (Selection bias)",
            "1.2",
            "Allocation concealment: Described the method used to conceal the allocation sequence in sufficient detail to determine whether intervention allocations could have been foreseen in advance of, or during, enrollment.",
        ),
        (
            "D3",
            "Blinding of participants and personnel (Performance bias)",
            "2.1",
            "Blinding (participants and personnel): Described all measures used, if any, to blind study participants and personnel from knowledge of which intervention a participant received and whether blinding was likely effective.",
        ),
        (
            "D4",
            "Blinding of outcome assessment (Detection bias)",
            "3.1",
            "Blinding (outcome assessment): Described all measures used, if any, to blind outcome assessors from knowledge of which intervention a participant received and whether blinding was likely effective.",
        ),
        (
            "D5",
            "Incomplete outcome data (Attrition bias)",
            "4.1",
            "Incomplete outcome data: Described completeness of outcome data for each main outcome, including attrition and exclusions from analysis, numbers in each group, and reasons.",
        ),
        (
            "D6",
            "Selective reporting (Reporting bias)",
            "5.1",
            "Selective reporting: Stated how the possibility of selective outcome reporting was examined and whether selective outcome reporting was detected.",
        ),
        (
            "D7",
            "Other sources of bias",
            "6.1",
            "Other sources of bias: Any important concerns about bias not addressed above (e.g. baseline imbalance, stopped early, funding/vested interest).",
        ),
    ]

    domains = []
    for idx, (short, name, code, prompt_q) in enumerate(items, start=1):
        domains.append(
            Domain(
                index=idx,
                short_name=short,
                name=name,
                judgement_function=_single_item_judgement,
                questions=[
                    Question(
                        code=code,
                        index=float(idx),
                        question=prompt_q,
                        allowed_answers=ROB1_ANSWERS,
                    )
                ],
            )
        )

    return Framework(
        tool_id="rob1",
        name="Cochrane RoB 1 (Modified Appendix D Tool)",
        version="2011 (Appendix D Form)",
        robvis_tool="ROB1",
        study_design="Randomized Controlled Trial (Legacy RoB 1)",
        citation="Higgins JPT, Altman DG, Gøtzsche PC, et al. The Cochrane Collaboration's tool for assessing risk of bias in randomised trials. BMJ 2011; 343: d5928.",
        overall_judgement_function=_rob1_overall,
        domains=domains,
    )
