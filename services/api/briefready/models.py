"""Typed data model for the brief engine.

The key safety property lives here: the brief composer only accepts
``ConfirmedItem`` objects, which can only be built from an ``Item`` whose
label is CONFIRMED and whose quote passed verification. Unclear or missing
information therefore cannot reach the brief as a value.
"""

from __future__ import annotations

from enum import StrEnum
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class Label(StrEnum):
    CONFIRMED = "confirmed"
    UNCLEAR = "unclear"
    MISSING = "missing"


class Source(StrEnum):
    RULES = "rules"
    AI = "ai"
    USER = "user"


Tone = Literal["friendly", "formal", "hinglish"]


class Quote(BaseModel):
    """An exact span of the client's own words.

    ``doc`` says which text the span belongs to: 0 is the original request,
    n is the client's n-th reply. Offsets are always into that text.
    """

    model_config = ConfigDict(frozen=True)

    text: str
    start: int = Field(ge=0)
    end: int = Field(ge=0)
    doc: int = Field(default=0, ge=0)


class Item(BaseModel):
    """One requirement-level finding about the request."""

    id: str
    field: str  # decision key, e.g. "deadline", "pages", "features"
    field_label: str = ""
    label: Label
    value: str = ""
    quote: Quote | None = None
    source: Source = Source.RULES
    reason: str = ""
    could_mean: list[str] = Field(default_factory=list)
    verified: bool = False
    impact: int = Field(default=3, ge=1, le=5)
    # items that contradict each other share a conflict id; none of them reaches the brief until one is chosen
    conflict: str | None = Field(default=None, max_length=40)


class ConfirmedItem(BaseModel):
    """An item that is allowed into the brief. Construct only via ``from_item``."""

    model_config = ConfigDict(frozen=True)

    field: str
    value: str
    quote: Quote

    @classmethod
    def from_item(cls, item: Item) -> ConfirmedItem:
        if item.label is not Label.CONFIRMED:
            raise ValueError(f"item {item.id} is {item.label}, not confirmed")
        if not item.verified or item.quote is None:
            raise ValueError(f"item {item.id} has no verified quote")
        if not item.value.strip():
            raise ValueError(f"item {item.id} has an empty value")
        return cls(field=item.field, value=item.value, quote=item.quote)


class Question(BaseModel):
    id: str
    field: str
    text: dict[str, str]  # tone -> question text
    why: str = ""
    score: float = 0.0
    based_on: Label = Label.MISSING
    quote: str | None = None
    options: list[str] = Field(default_factory=list)  # tap-to-answer choices for the client
    multi: bool = False


class ChecklistItem(BaseModel):
    id: str
    text: str
    status: Literal["confirmed", "needs_confirmation"]
    field: str | None = None


class BriefSection(BaseModel):
    key: str
    title: str
    lines: list[str]
    confirmed: bool


class Brief(BaseModel):
    title: str
    sections: list[BriefSection]
    markdown: str


class StageTiming(BaseModel):
    stage: str
    ms: float


class Meta(BaseModel):
    project_type: str
    project_type_label: str
    mode: Literal["ai", "rules"]
    ai_provider: str | None = None
    graph_source: Literal["neo4j", "bundled"]
    stages: list[StageTiming] = Field(default_factory=list)
    pii_masked: int = 0
    injection_flagged: bool = False
    rejected_quotes: int = 0
    warnings: list[str] = Field(default_factory=list)


class Counts(BaseModel):
    confirmed: int
    unclear: int
    missing: int
    readiness: int  # 0-100


class CustomQuestion(BaseModel):
    """One of the freelancer's "usual questions", asked on every brief of a project type."""

    key: str = Field(pattern=r"^u-[a-z0-9-]{1,40}$")
    project_type: str = Field(max_length=30)  # a project type key, or "any"
    label: str = Field(min_length=1, max_length=60)
    question: str = Field(min_length=3, max_length=240)
    impact: int = Field(default=3, ge=1, le=5)
    keywords: list[str] = Field(default_factory=list, max_length=8)


MAX_CUSTOM = 15


class AnalyzeRequest(BaseModel):
    text: str = Field(min_length=1, max_length=8000)
    project_type: str | None = None
    custom: list[CustomQuestion] = Field(default_factory=list, max_length=MAX_CUSTOM)


class Change(BaseModel):
    """What one client reply changed, for the "What changed" panel."""

    field: str
    field_label: str
    kind: Literal["answered", "clarified", "updated", "added", "still_open"]
    before: Label | None
    after: Label
    value: str
    quote: str | None = None


class Conflict(BaseModel):
    """Two statements in the client's own words that cannot both be true, or a scope the budget may not cover."""

    id: str
    kind: Literal["contradiction", "risk"]
    field: str
    field_label: str = ""
    message: str
    quotes: list[str] = Field(default_factory=list)
    item_ids: list[str] = Field(default_factory=list)


class AnalyzeResponse(BaseModel):
    request: str
    items: list[Item]
    questions: list[Question]
    checklist: list[ChecklistItem]
    brief: Brief
    counts: Counts
    meta: Meta
    replies: list[str] = Field(default_factory=list)
    changes: list[Change] = Field(default_factory=list)
    conflicts: list[Conflict] = Field(default_factory=list)


MAX_REPLIES = 10


class RecomposeRequest(BaseModel):
    """Items edited in the UI (relabelled, re-valued, dismissed) -> fresh brief."""

    request: str = Field(max_length=8000)
    project_type: str
    items: list[Item]
    replies: list[str] = Field(default_factory=list, max_length=MAX_REPLIES)
    custom: list[CustomQuestion] = Field(default_factory=list, max_length=MAX_CUSTOM)


class QuestionRef(BaseModel):
    """A question in the order the user sent it, so "1. ..." in the reply can be matched to it."""

    field: str | None = None
    quote: str | None = None
    text: str = ""


class ReplyRequest(BaseModel):
    """The client answered: fold their reply into the findings."""

    request: str = Field(max_length=8000)
    project_type: str
    items: list[Item]
    replies: list[str] = Field(default_factory=list, max_length=MAX_REPLIES - 1)
    reply: str = Field(min_length=1, max_length=8000)
    questions: list[QuestionRef] = Field(default_factory=list, max_length=30)
    custom: list[CustomQuestion] = Field(default_factory=list, max_length=MAX_CUSTOM)
