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
    sources_disagree: bool = False  # true when sources give different values for the same thing


class Citation(BaseModel):
    document_id: str
    title : str # shown to the user, so they can judge the source
    page: int
    quote: str


class Answer(BaseModel):
    status: Literal["answered", "not_found"]
    answer: str
    citations: list[Citation]
    dropped: int = 0  # how many of the model's citations failed the check
    dropped_quotes: list[str] = []  # the quotes that failed the check, for debugging
    sources_disagree: bool = False