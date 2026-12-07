from __future__ import annotations

from typing import Annotated, Literal, Optional
import uuid

from pydantic import BaseModel, BeforeValidator, ConfigDict, Field


def _norm_mode(value: object) -> object:
    return value.strip().upper() if isinstance(value, str) else value


ParaphraseMode = Annotated[Literal["SENTENCE", "PARAGRAPH"], BeforeValidator(_norm_mode)]


class ParaphraseVariation(BaseModel):
    option_id: int
    style: str
    text: str
    predicted_score: float
    source_overlap_pct: Optional[float] = None
    similar_to_source: bool = False

    model_config = ConfigDict(from_attributes=True)


class ParaphraseRequest(BaseModel):
    sentence_id: uuid.UUID
    mode: ParaphraseMode = "SENTENCE"
    preferred_engine: str = "auto"


class ParaphraseResponse(BaseModel):
    sentence_id: uuid.UUID
    mode: str
    variations: list[ParaphraseVariation]
    active_engine: str

    model_config = ConfigDict(from_attributes=True)


class ApplyParaphraseRequest(BaseModel):
    sentence_id: uuid.UUID
    selected_text: str = Field(..., min_length=3, max_length=15000)
    selected_html: Optional[str] = Field(default=None, max_length=30000)
    mode: ParaphraseMode = Field(default="SENTENCE")


class ApplyParaphraseResponse(BaseModel):
    sentence_id: uuid.UUID
    current_text: str
    match_type: str = "RESOLVED_GREEN"
    new_similarity: float
    new_composite_score: float
    is_modified: bool = True
    plagiarism_passed: bool = True
    ai_warning: bool = False
    ai_reason: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)
