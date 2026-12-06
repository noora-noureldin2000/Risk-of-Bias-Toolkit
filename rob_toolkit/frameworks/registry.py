from typing import Callable

from rob_toolkit.frameworks.jbi import (
    get_jbi_cross_sectional_framework,
    get_jbi_qualitative_framework,
    get_jbi_quasi_experimental_framework,
)
from rob_toolkit.frameworks.nos import (
    get_nos_case_control_framework,
    get_nos_cohort_framework,
    get_nos_cross_sectional_framework,
)
from rob_toolkit.frameworks.quadas import (
    get_quadas2_framework,
    get_quadas3_framework,
)
from rob_toolkit.frameworks.quips import get_quips_framework
from rob_toolkit.frameworks.reviews import get_amstar2_framework, get_robis_framework
from rob_toolkit.frameworks.rob1 import get_rob1_framework
from rob_toolkit.frameworks.rob2 import (
    get_rob2_cluster_framework,
    get_rob2_crossover_framework,
    get_rob2_framework,
)
from rob_toolkit.frameworks.robins_e import get_robins_e_framework
from rob_toolkit.frameworks.robins_i import get_robins_i_framework
from rob_toolkit.types import Framework

FRAMEWORK_FACTORIES: dict[str, Callable[[], Framework]] = {
    "rob2": lambda: get_rob2_framework("assignment"),
    "rob2_adhering": lambda: get_rob2_framework("adhering"),
    "rob2_cluster": get_rob2_cluster_framework,
    "rob2_crossover": get_rob2_crossover_framework,
    "rob1": get_rob1_framework,
    "robins_i": get_robins_i_framework,
    "robins_e": get_robins_e_framework,
    "nos_cohort": get_nos_cohort_framework,
    "nos_case_control": get_nos_case_control_framework,
    "nos_cross_sectional": get_nos_cross_sectional_framework,
    "quadas_2": get_quadas2_framework,
    "quadas_3": get_quadas3_framework,
    "quips": get_quips_framework,
    "amstar_2": get_amstar2_framework,
    "robis": get_robis_framework,
    "jbi_quasi_experimental": get_jbi_quasi_experimental_framework,
    "jbi_cross_sectional": get_jbi_cross_sectional_framework,
    "jbi_qualitative": get_jbi_qualitative_framework,
}

# Friendly aliases
TOOL_ALIASES: dict[str, str] = {
    "rob2.0": "rob2",
    "rob-2": "rob2",
    "rob 2": "rob2",
    "rob2-itt": "rob2",
    "rob2-pp": "rob2_adhering",
    "rob2-cluster": "rob2_cluster",
    "rob2-crossover": "rob2_crossover",
    "rob-1": "rob1",
    "robins-i": "robins_i",
    "robinsi": "robins_i",
    "robins-e": "robins_e",
    "robinse": "robins_e",
    "nos": "nos_cohort",
    "nos-cohort": "nos_cohort",
    "nos-case-control": "nos_case_control",
    "nos-cross-sectional": "nos_cross_sectional",
    "quadas2": "quadas_2",
    "quadas-2": "quadas_2",
    "quadas3": "quadas_3",
    "quadas-3": "quadas_3",
    "amstar2": "amstar_2",
    "amstar-2": "amstar_2",
}


def normalize_tool_id(tool_id: str) -> str:
    key = tool_id.strip().lower().replace(" ", "_")
    return TOOL_ALIASES.get(key.replace("_", "-"), TOOL_ALIASES.get(key, key))


def get_framework(tool_id: str) -> Framework:
    canonical = normalize_tool_id(tool_id)
    if canonical not in FRAMEWORK_FACTORIES:
        available = ", ".join(sorted(FRAMEWORK_FACTORIES.keys()))
        raise ValueError(f"Unknown RoB tool '{tool_id}'. Available tools: {available}")
    return FRAMEWORK_FACTORIES[canonical]()


def list_frameworks() -> list[dict[str, str]]:
    items = []
    for tid in FRAMEWORK_FACTORIES:
        fw = FRAMEWORK_FACTORIES[tid]()
        items.append(
            {
                "tool_id": fw.tool_id,
                "name": fw.name,
                "robvis_tool": fw.robvis_tool,
                "study_design": fw.study_design,
                "domains": str(len(fw.domains)),
                "questions": str(sum(len(d.questions) for d in fw.domains)),
            }
        )
    return items


def attach_judgement_functions(framework: Framework) -> Framework:
    """Re-attach deterministic domain & overall judgement functions after loading from JSON."""
    canonical = normalize_tool_id(framework.tool_id)
    if canonical not in FRAMEWORK_FACTORIES:
        return framework
    template = FRAMEWORK_FACTORIES[canonical]()
    framework.overall_judgement_function = template.overall_judgement_function
    tmpl_by_idx = {d.index: d for d in template.domains}
    for d in framework.domains:
        if d.index in tmpl_by_idx:
            d.judgement_function = tmpl_by_idx[d.index].judgement_function
    return framework
