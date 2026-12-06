from typing import Callable, Optional
from pydantic import BaseModel, Field

from rob_toolkit.types._question_types import Question


class Domain(BaseModel):
    """A bias domain containing signaling questions and a judgement rule."""

    questions: list[Question] = Field(default_factory=list)
    name: str = ""
    short_name: str = ""
    index: int = 0
    is_overall: bool = False
    applicability_question: Optional[str] = None
    applicability_judgement: Optional[str] = None
    explicit_judgement: Optional[str] = None
    human_judgement_override: Optional[str] = None
    judgement_rationale: Optional[str] = None
    judgement_function: Optional[Callable[["Domain"], str | None]] = Field(
        default=None, exclude=True
    )

    @property
    def judgement(self) -> str | None:
        if self.human_judgement_override:
            return self.human_judgement_override
        if self.judgement_function is not None:
            computed = self.judgement_function(self)
            if computed is not None:
                return computed
        return self.explicit_judgement
