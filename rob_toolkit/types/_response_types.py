from typing import Literal, Optional
from pydantic import BaseModel, Field


class VerifiedEvidence(BaseModel):
    """A verbatim quote extracted from the manuscript and verified against parsed text."""

    quote: str
    source_page: Optional[int] = None
    verification_status: Literal["exact", "fuzzy", "unverified", "not_applicable"] = (
        "unverified"
    )
    match_score: float = 0.0


class ReasonedResponseWithEvidence(BaseModel):
    """Structured response for a single signaling question or checklist item."""

    response: str
    reasoning: str
    evidence: list[str] = Field(default_factory=list)
    verified_evidence: list[VerifiedEvidence] = Field(default_factory=list)
    source_pages: list[int] = Field(default_factory=list)
    human_override: Optional[str] = None
    human_note: Optional[str] = None

    @property
    def effective_response(self) -> str:
        return self.human_override if self.human_override is not None else self.response
