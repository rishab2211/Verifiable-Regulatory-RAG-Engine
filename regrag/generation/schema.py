"""The exact shape the model's answer must have."""

from typing import Literal

from pydantic import BaseModel, Field


class ModelCitation(BaseModel):
    source: int = Field(ge=1)  # which numbered chunk the quote is from: 1 to 5
    quote: str  # copied word for word from that chunk


class ModelAnswer(BaseModel):
    status: Literal["answered", "not_found"]
    answer: str
    citations: list[ModelCitation]