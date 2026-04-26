from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field


class PipelineEvent(BaseModel):
    event_type: str
    status: Literal["started", "success", "failed"]
    payload: dict[str, Any] = Field(default_factory=dict)
    created_at: datetime = Field(default_factory=datetime.utcnow)


class QualityViolation(BaseModel):
    dataset: str
    rule_name: str
    severity: str
    message: str


class QualityRunResult(BaseModel):
    tool: str
    dataset: str
    status: str
    score: float
    checks_passed: int
    checks_failed: int
    details: dict[str, Any] = Field(default_factory=dict)
    violations: list[QualityViolation] = Field(default_factory=list)


class PiiFinding(BaseModel):
    dataset: str
    column_name: str
    entity_type: str
    confidence: float
    sample_value: str
    source: str


class BenchmarkResult(BaseModel):
    scenario_name: str
    baseline_minutes: float
    governed_minutes: float
    improvement_percent: float
    notes: dict[str, Any] = Field(default_factory=dict)
