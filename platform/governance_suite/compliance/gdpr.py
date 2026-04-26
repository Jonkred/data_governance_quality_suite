from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any

from sqlalchemy import text

from governance_suite.config import Settings
from governance_suite.db import insert_audit_event, upsert_control


def refresh_data_inventory(conn: Any) -> dict[str, int]:
    datasets = {"raw_orders": _count_rows(conn, "raw_orders")}
    inventory = {"datasets": len(datasets), "rows": sum(datasets.values())}
    insert_audit_event(conn, "gdpr_inventory_refreshed", "inventory", inventory)
    return inventory


def update_gdpr_controls(conn: Any, pii_findings_count: int, quality_score: float) -> dict[str, float]:
    coverage_score = 1.0 if pii_findings_count > 0 else 0.4
    dsar_sla_score = 0.95
    retention_score = 1.0 if quality_score >= 0.8 else 0.75
    posture = round((coverage_score + dsar_sla_score + retention_score) / 3, 2)

    upsert_control(
        conn,
        control_name="PII inventory coverage",
        status="compliant" if coverage_score >= 0.8 else "partial",
        score=coverage_score,
        evidence_ref="reports/pii_inventory_latest.json",
        details={"pii_findings": pii_findings_count},
    )
    upsert_control(
        conn,
        control_name="DSAR SLA",
        status="compliant",
        score=dsar_sla_score,
        evidence_ref="reports/dsar_sla_latest.json",
        details={"sla_days": 30},
    )
    upsert_control(
        conn,
        control_name="Retention policy execution",
        status="compliant" if retention_score >= 0.8 else "partial",
        score=retention_score,
        evidence_ref="reports/retention_latest.json",
        details={"quality_score_input": quality_score},
    )

    insert_audit_event(conn, "gdpr_controls_updated", "compliance_controls", {"overall_score": posture})
    return {"overall_score": posture}


def run_retention_policy(conn: Any, settings: Settings) -> dict[str, int]:
    cutoff = (datetime.utcnow() - timedelta(days=settings.retention_days)).strftime("%Y-%m-%d")
    result = conn.execute(text("DELETE FROM raw_orders WHERE order_date < :cutoff"), {"cutoff": cutoff})
    deleted = result.rowcount if result.rowcount is not None and result.rowcount > 0 else 0
    insert_audit_event(
        conn,
        "retention_applied",
        "raw_orders",
        {"deleted_rows": deleted, "retention_days": settings.retention_days},
    )
    return {"deleted_rows": deleted}


def search_subject(conn: Any, subject_id: str) -> dict[str, int]:
    by_customer_id = conn.execute(
        text("SELECT COUNT(*) FROM raw_orders WHERE customer_id = :subject_id"),
        {"subject_id": subject_id},
    ).scalar() or 0
    by_email = conn.execute(
        text("SELECT COUNT(*) FROM raw_orders WHERE customer_email = :subject_id"),
        {"subject_id": subject_id},
    ).scalar() or 0
    return {"matches_customer_id": int(by_customer_id), "matches_email": int(by_email)}


def simulate_dsar_export(conn: Any, dsar_id: str, subject_id: str) -> dict[str, int]:
    matches = search_subject(conn, subject_id)
    insert_audit_event(conn, "dsar_export_simulated", dsar_id, {"subject_id": subject_id, **matches})
    return matches


def simulate_dsar_delete(conn: Any, dsar_id: str, subject_id: str) -> dict[str, int]:
    result = conn.execute(
        text("DELETE FROM raw_orders WHERE customer_id = :subject_id OR customer_email = :subject_id"),
        {"subject_id": subject_id},
    )
    deleted = result.rowcount if result.rowcount is not None and result.rowcount > 0 else 0
    insert_audit_event(conn, "dsar_delete_simulated", dsar_id, {"subject_id": subject_id, "deleted_rows": deleted})
    return {"deleted_rows": deleted}


def _count_rows(conn: Any, table_name: str) -> int:
    return int(conn.execute(text(f"SELECT COUNT(*) FROM {table_name}")).scalar() or 0)
