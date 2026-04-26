from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class OrmBaseModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class QualityViolation(OrmBaseModel):
    id: str
    run_id: str
    dataset: str
    rule_name: str
    severity: str
    message: str
    resolved: bool
    created_at: datetime


class QualityRun(OrmBaseModel):
    id: str
    tool: str
    status: str
    dataset: str
    score: float
    checks_passed: int
    checks_failed: int
    details: dict[str, Any]
    created_at: datetime


class PiiFinding(OrmBaseModel):
    id: str
    dataset: str
    column_name: str
    entity_type: str
    confidence: float
    sample_value: str
    source: str
    created_at: datetime


class ComplianceControlStatus(OrmBaseModel):
    id: str
    control_name: str
    framework: str
    status: str
    score: float
    evidence_ref: str
    details: dict[str, Any]
    created_at: datetime


class DsarRequestCreate(OrmBaseModel):
    subject_id: str = Field(min_length=1, max_length=128)
    request_type: str = Field(pattern="^(export|delete)$")
    dataset_scope: str = "all"


class DsarRequest(OrmBaseModel):
    id: str
    subject_id: str
    request_type: str
    status: str
    dataset_scope: str
    due_date: datetime
    created_at: datetime
    updated_at: datetime | None


class AuditEvent(OrmBaseModel):
    id: str
    event_type: str
    actor: str
    entity_id: str
    details: dict[str, Any]
    created_at: datetime


class BenchmarkResult(OrmBaseModel):
    id: str
    scenario_name: str
    baseline_minutes: float
    governed_minutes: float
    improvement_percent: float
    notes: dict[str, Any]
    created_at: datetime


class CatalogAsset(OrmBaseModel):
    id: str
    asset_name: str
    dataset: str
    owner: str
    trust_status: str
    amundsen_url: str
    tags: dict[str, Any]
    created_at: datetime


class CompliancePosture(OrmBaseModel):
    overall_score: float
    controls_total: int
    controls_passing: int
    controls: list[ComplianceControlStatus]


class ComplianceOverview(OrmBaseModel):
    posture: CompliancePosture
    benchmark: BenchmarkResult | None = None


class ApiMessage(OrmBaseModel):
    message: str
