from pathlib import Path
from typing import Callable, Optional
from pydantic import BaseModel, Field

from rob_toolkit.types._domain_types import Domain


class Framework(BaseModel):
    """Top-level container for a Risk of Bias / Critical Appraisal framework."""

    tool_id: str = "rob2"
    name: str = ""
    version: str = ""
    robvis_tool: str = "ROB2"
    study_design: str = ""
    citation: str = ""
    domains: list[Domain] = Field(default_factory=list)
    manuscript: Optional[str] = None
    study_label: Optional[str] = None
    outcome_assessed: Optional[str] = None
    effect_of_interest: Optional[str] = None
    assessor: Optional[str] = None
    weight: float = 1.0
    nct_number: Optional[str] = None
    explicit_overall_judgement: Optional[str] = None
    overall_judgement_function: Optional[Callable[["Framework"], str | None]] = Field(
        default=None, exclude=True
    )
    metadata: dict = Field(default_factory=dict)

    @property
    def judgement(self) -> str | None:
        if self.overall_judgement_function is not None:
            computed = self.overall_judgement_function(self)
            if computed is not None:
                return computed
        if self.explicit_overall_judgement is not None:
            return self.explicit_overall_judgement

        ranking = {
            "low": 0,
            "good": 0,
            "some concerns": 1,
            "moderate": 1,
            "unclear": 1,
            "fair": 1,
            "high": 2,
            "serious": 2,
            "poor": 2,
            "very high": 3,
            "critical": 3,
            "critically low": 3,
        }
        canonical = {
            0: "Low",
            1: "Some concerns",
            2: "High",
            3: "Critical",
        }

        worst = -1
        for domain in self.domains:
            if domain.is_overall or domain.name.lower() == "overall":
                continue
            j = domain.judgement
            if j is None:
                return None
            score = ranking.get(j.strip().lower(), -1)
            if score > worst:
                worst = score
        if worst < 0:
            return None
        return canonical[worst]

    def __str__(self) -> str:
        lines = [f"Framework: {self.name} ({self.tool_id})"]
        if self.manuscript:
            lines.append(f"Manuscript: {self.manuscript}")
        if self.study_design:
            lines.append(f"Study Design: {self.study_design}")
        if self.judgement:
            lines.append(f"Overall Judgement: {self.judgement}")
        for domain in self.domains:
            lines.append(f"\nDomain {domain.index}: {domain.name}")
            if domain.judgement:
                lines.append(f"  Domain Judgement: {domain.judgement}")
            for question in domain.questions:
                lines.append(f"  {question.question}")
                if question.response:
                    lines.append(f"    Response: {question.effective_answer}")
                    lines.append(f"    Reasoning: {question.response.reasoning}")
                    for ev in question.response.evidence:
                        lines.append(f"    Evidence: {ev}")
                else:
                    lines.append("    Response: Not answered")
        return "\n".join(lines)

    def save(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(self.model_dump_json(indent=2), encoding="utf-8")

    @classmethod
    def load(cls, path: Path) -> "Framework":
        fw = cls.model_validate_json(path.read_text(encoding="utf-8"))
        # Re-attach deterministic judgement functions from registry if available
        try:
            from rob_toolkit.frameworks.registry import attach_judgement_functions

            attach_judgement_functions(fw)
        except Exception:
            pass
        return fw
