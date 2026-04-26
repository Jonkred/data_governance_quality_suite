from __future__ import annotations

from datetime import datetime, timedelta, timezone

from sqlalchemy import desc, func, select
from sqlalchemy.orm import Session

from app.models.domain import (
    AuditEvent,
    BenchmarkResult,
    CatalogAsset,
    ComplianceControlStatus,
    DsarRequest,
    PiiFinding,
    QualityRun,
    QualityViolation,
)


def list_quality_runs(db: Session, limit: int = 50) -> list[QualityRun]:
    stmt = select(QualityRun).order_by(desc(QualityRun.created_at)).limit(limit)
    return list(db.scalars(stmt))


def list_quality_violations(db: Session, limit: int = 100) -> list[QualityViolation]:
    stmt = select(QualityViolation).order_by(desc(QualityViolation.created_at)).limit(limit)
    return list(db.scalars(stmt))


def list_quality_rules() -> list[dict[str, str]]:
    return [
        {"rule_name": "orders_unique_id", "owner": "data-quality", "tool": "great_expectations"},
        {"rule_name": "orders_non_negative_sales", "owner": "data-quality", "tool": "great_expectations"},
        {"rule_name": "orders_freshness_24h", "owner": "data-quality", "tool": "soda"},
        {"rule_name": "orders_volume_anomaly", "owner": "data-quality", "tool": "soda"},
    ]


def list_pii_findings(db: Session, limit: int = 100) -> list[PiiFinding]:
    stmt = select(PiiFinding).order_by(desc(PiiFinding.created_at)).limit(limit)
    return list(db.scalars(stmt))


def list_controls(db: Session) -> list[ComplianceControlStatus]:
    stmt = select(ComplianceControlStatus).order_by(ComplianceControlStatus.control_name)
    return list(db.scalars(stmt))


def get_compliance_posture(db: Session) -> dict:
    controls = list_controls(db)
    if not controls:
        return {"overall_score": 0.0, "controls_total": 0, "controls_passing": 0, "controls": []}
    passing = sum(1 for c in controls if c.status.lower() in {"pass", "ready", "compliant"})
    score = round(sum(c.score for c in controls) / len(controls), 2)
    return {
        "overall_score": score,
        "controls_total": len(controls),
        "controls_passing": passing,
        "controls": controls,
    }


def list_dsar_requests(db: Session, limit: int = 100) -> list[DsarRequest]:
    stmt = select(DsarRequest).order_by(desc(DsarRequest.created_at)).limit(limit)
    return list(db.scalars(stmt))


def create_dsar_request(db: Session, subject_id: str, request_type: str, dataset_scope: str) -> DsarRequest:
    due = datetime.now(timezone.utc) + timedelta(days=30)
    dsar = DsarRequest(
        subject_id=subject_id,
        request_type=request_type,
        dataset_scope=dataset_scope,
        status="submitted",
        due_date=due,
    )
    db.add(dsar)
    db.flush()
    _create_audit_event(db, "dsar_created", dsar.id, {"subject_id": subject_id, "request_type": request_type})
    db.commit()
    db.refresh(dsar)
    return dsar


def mark_dsar_status(db: Session, dsar_id: str, new_status: str, actor: str, details: dict | None = None) -> DsarRequest | None:
    dsar = db.get(DsarRequest, dsar_id)
    if not dsar:
        return None
    dsar.status = new_status
    _create_audit_event(db, f"dsar_{new_status}", dsar.id, details or {}, actor=actor)
    db.commit()
    db.refresh(dsar)
    return dsar


def list_audit_events(db: Session, limit: int = 100) -> list[AuditEvent]:
    stmt = select(AuditEvent).order_by(desc(AuditEvent.created_at)).limit(limit)
    return list(db.scalars(stmt))


def list_catalog_assets(db: Session, limit: int = 100) -> list[CatalogAsset]:
    stmt = select(CatalogAsset).order_by(desc(CatalogAsset.created_at)).limit(limit)
    return list(db.scalars(stmt))


def latest_benchmark(db: Session) -> BenchmarkResult | None:
    stmt = select(BenchmarkResult).order_by(desc(BenchmarkResult.created_at)).limit(1)
    return db.scalars(stmt).first()


def upsert_control(
    db: Session,
    control_name: str,
    status: str,
    score: float,
    evidence_ref: str,
    details: dict | None = None,
    framework: str = "GDPR",
) -> ComplianceControlStatus:
    existing = db.scalar(select(ComplianceControlStatus).where(ComplianceControlStatus.control_name == control_name))
    if existing:
        existing.status = status
        existing.score = score
        existing.evidence_ref = evidence_ref
        existing.details = details or {}
        db.commit()
        db.refresh(existing)
        return existing

    control = ComplianceControlStatus(
        control_name=control_name,
        status=status,
        score=score,
        evidence_ref=evidence_ref,
        details=details or {},
        framework=framework,
    )
    db.add(control)
    db.commit()
    db.refresh(control)
    return control


def ensure_seed_data(db: Session) -> None:
    quality_count = db.scalar(select(func.count(QualityRun.id))) or 0
    if quality_count == 0:
        db.add(
            QualityRun(
                tool="great_expectations",
                status="success",
                dataset="fct_orders",
                score=0.97,
                checks_passed=14,
                checks_failed=1,
                details={"checkpoint": "orders_checkpoint"},
            )
        )

    control_count = db.scalar(select(func.count(ComplianceControlStatus.id))) or 0
    if control_count == 0:
        db.add_all(
            [
                ComplianceControlStatus(
                    control_name="PII inventory coverage",
                    status="compliant",
                    score=1.0,
                    evidence_ref="reports/pii_inventory_latest.json",
                    details={"datasets_covered": 3},
                ),
                ComplianceControlStatus(
                    control_name="DSAR SLA",
                    status="compliant",
                    score=0.95,
                    evidence_ref="reports/dsar_sla_latest.json",
                    details={"within_sla_percent": 95},
                ),
            ]
        )

    asset_count = db.scalar(select(func.count(CatalogAsset.id))) or 0
    if asset_count == 0:
        db.add(
            CatalogAsset(
                asset_name="fct_orders",
                dataset="analytics.fct_orders",
                owner="data-analytics",
                trust_status="trusted",
                amundsen_url="http://localhost:5000/table_detail/analytics/fct_orders",
                tags={"domain": "ecommerce", "pii": "limited"},
            )
        )

    benchmark_count = db.scalar(select(func.count(BenchmarkResult.id))) or 0
    if benchmark_count == 0:
        db.add(
            BenchmarkResult(
                scenario_name="incident_response_cycle",
                baseline_minutes=120.0,
                governed_minutes=36.0,
                improvement_percent=70.0,
                notes={"method": "replay benchmark"},
            )
        )

    db.commit()


def _create_audit_event(db: Session, event_type: str, entity_id: str, details: dict, actor: str = "system") -> None:
    db.add(AuditEvent(event_type=event_type, entity_id=entity_id, details=details, actor=actor))
