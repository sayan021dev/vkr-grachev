from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


class MetricStatus(str, Enum):
    observed = "observed"
    missing = "missing"
    not_applicable = "not_applicable"


class AssessmentMode(str, Enum):
    extended = "extended"
    fstec = "fstec"


class Evidence(BaseModel):
    name: str = ""
    type: str = ""
    comment: str = ""
    timestamp: str = Field(default_factory=utc_now)


class MetricDefinition(BaseModel):
    metric_id: str
    name: str
    description: str
    block: str
    value_type: str
    weight: float
    normalization: dict[str, Any]
    framework_reference: str | None = None
    recommendation: str


class MetricValue(BaseModel):
    metric_id: str
    raw_value: float | bool | None = None
    status: MetricStatus = MetricStatus.missing
    source: str = "Ручной ввод"
    evidence: Evidence = Field(default_factory=Evidence)
    timestamp: str = Field(default_factory=utc_now)
    applicable: bool = True


class MetricResult(BaseModel):
    definition: MetricDefinition
    value: MetricValue
    normalized_value: float | None


class BlockResult(BaseModel):
    block: str
    name: str
    score: float | None
    coverage: float
    observed_count: int
    applicable_count: int


class Recommendation(BaseModel):
    metric_id: str
    problem: str
    block: str
    current_value: float | None
    impact: float
    priority: str
    measure: str
    explanation: str
    framework_reference: str | None = None
    source: str = ""
    evidence: str = ""


class AssessmentResult(BaseModel):
    object_id: int
    mode: AssessmentMode
    profile_id: str
    score: float
    coverage: float
    status_label: str
    blocks: list[BlockResult]
    metrics: list[MetricResult]
    recommendations: list[Recommendation]
    label: str | None = None
    created_at: str = Field(default_factory=utc_now)

