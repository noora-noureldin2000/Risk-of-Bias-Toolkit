from typing import Optional
from pydantic import BaseModel

from rob_toolkit.types._response_types import ReasonedResponseWithEvidence


class Question(BaseModel):
    """An individual signaling question or appraisal item within a domain."""

    question: str
    allowed_answers: list[str] | None = [
        "Yes",
        "Probably Yes",
        "Probably No",
        "No",
        "No Information",
        "Not Applicable",
    ]
    index: float = 0.0
    code: str = ""
    guidance: str = ""
    is_required: bool = True
    is_critical: bool = False
    response: Optional[ReasonedResponseWithEvidence] = None

    @property
    def effective_answer(self) -> Optional[str]:
        if self.response is None:
            return None
        return self.response.effective_response
