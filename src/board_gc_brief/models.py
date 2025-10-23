from datetime import datetime
from typing import Optional, Literal
from pydantic import BaseModel, Field
from uuid import uuid4


class BriefInput(BaseModel):
    """Validated input from any source."""
    topic: str = Field(..., min_length=5, max_length=500)
    bullets: list[str] = Field(..., min_length=1)
    author: str = "Arshia"
    tags: list[str] = Field(default_factory=lambda: ["board-brief", "gc-brief"])
    include_irac: Optional[bool] = None  # None = AI decides
    include_counterarguments: bool = True
    metadata: dict = Field(default_factory=dict)


class Option(BaseModel):
    """A decision option with pros/cons."""
    title: str
    description: str
    pros: list[str]
    cons: list[str]


class Risk(BaseModel):
    """Risk with mitigation."""
    description: str
    mitigation: str
    severity: Literal["low", "medium", "high"]


class IRACAnalysis(BaseModel):
    """Legal analysis structure."""
    issue: str
    rule: str
    application: str
    conclusion: str


class Brief(BaseModel):
    """Generated brief content."""
    topic: str
    bluf: str  # Bottom Line Up Front
    options: list[Option]
    risks: list[Risk]
    suggested_ask: str
    irac: Optional[IRACAnalysis] = None

    # Metadata
    author: str
    tags: list[str]
    created_at: datetime
    version: int = 1
    brief_id: str = Field(default_factory=lambda: str(uuid4()))
