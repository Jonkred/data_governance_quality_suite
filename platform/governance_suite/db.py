from __future__ import annotations

import json
from contextlib import contextmanager
from datetime import datetime
from typing import Any, Generator

from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine

from governance_suite.config import Settings
from governance_suite.contracts import BenchmarkResult, PipelineEvent, PiiFinding, QualityRunResult


def get_engine(settings: Settings) -> Engine:
    return create_engine(settings.database_url, pool_pre_ping=True)


@contextmanager
def session(settings: Settings) -> Generator[Any, None, None]:
    engine = get_engine(settings)
    with engine.begin() as conn:
        yield conn


def ensure_schema(settings: Settings) -> None:
    statements = [
        """
        CREATE TABLE IF NOT EXISTS raw_orders (
            order_id TEXT,
            order_date TEXT,
            ship_date TEXT,
            customer_name TEXT,
            customer_email TEXT,
            customer_phone TEXT,
            customer_id TEXT,
            segment TEXT,
            country TEXT,
            city TEXT,
            state TEXT,
            postal_code TEXT,
            region TEXT,
            category TEXT,
            sub_category TEXT,
            product_name TEXT,
            sales REAL,
            quantity INTEGER,
            discount REAL,
            profit REAL,
            ingested_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
        """,
        """
        CREATE TABLE IF NOT EXISTS quality_runs (
            id TEXT PRIMARY KEY,
            tool TEXT NOT NULL,
            status TEXT NOT NULL,
            dataset TEXT NOT NULL,
            score REAL NOT NULL,
            checks_passed INTEGER NOT NULL,
            checks_failed INTEGER NOT NULL,
            details TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
        """,
        """
        CREATE TABLE IF NOT EXISTS quality_violations (
            id TEXT PRIMARY KEY,
            run_id TEXT NOT NULL,
            dataset TEXT NOT NULL,
            rule_name TEXT NOT NULL,
            severity TEXT NOT NULL,
            message TEXT NOT NULL,
            resolved BOOLEAN DEFAULT FALSE,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
        """,
        """
        CREATE TABLE IF NOT EXISTS pii_findings (
            id TEXT PRIMARY KEY,
            dataset TEXT NOT NULL,
            column_name TEXT NOT NULL,
            entity_type TEXT NOT NULL,
            confidence REAL NOT NULL,
            sample_value TEXT NOT NULL,
            source TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
        """,
        """
        CREATE TABLE IF NOT EXISTS compliance_controls (
            id TEXT PRIMARY KEY,
            control_name TEXT UNIQUE NOT NULL,
            framework TEXT NOT NULL,
            status TEXT NOT NULL,
            score REAL NOT NULL,
            evidence_ref TEXT NOT NULL,
            details TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
        """,
        """
        CREATE TABLE IF NOT EXISTS dsar_requests (
            id TEXT PRIMARY KEY,
            subject_id TEXT NOT NULL,
            request_type TEXT NOT NULL,
            status TEXT NOT NULL,
            dataset_scope TEXT NOT NULL,
            due_date TIMESTAMP NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
        """,
        """
        CREATE TABLE IF NOT EXISTS audit_events (
            id TEXT PRIMARY KEY,
            event_type TEXT NOT NULL,
            actor TEXT NOT NULL,
            entity_id TEXT NOT NULL,
            details TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
        """,
        """
        CREATE TABLE IF NOT EXISTS benchmark_results (
            id TEXT PRIMARY KEY,
            scenario_name TEXT NOT NULL,
            baseline_minutes REAL NOT NULL,
            governed_minutes REAL NOT NULL,
            improvement_percent REAL NOT NULL,
            notes TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
        """,
        """
        CREATE TABLE IF NOT EXISTS catalog_assets (
            id TEXT PRIMARY KEY,
            asset_name TEXT NOT NULL,
            dataset TEXT NOT NULL,
            owner TEXT NOT NULL,
            trust_status TEXT NOT NULL,
            amundsen_url TEXT NOT NULL,
            tags TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
        """,
        """
        CREATE TABLE IF NOT EXISTS pipeline_events (
            id TEXT PRIMARY KEY,
            event_type TEXT NOT NULL,
            status TEXT NOT NULL,
            payload TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
        """,
    ]
    engine = get_engine(settings)
    with engine.begin() as conn:
        for statement in statements:
            conn.execute(text(statement))


def insert_pipeline_event(conn: Any, event: PipelineEvent) -> None:
    conn.execute(
        text(
            """
            INSERT INTO pipeline_events (id, event_type, status, payload, created_at)
            VALUES (:id, :event_type, :status, :payload, :created_at)
            """
        ),
        {
            "id": f"{event.event_type}-{datetime.utcnow().timestamp()}",
            "event_type": event.event_type,
            "status": event.status,
            "payload": json.dumps(event.payload),
            "created_at": event.created_at,
        },
    )


def insert_quality_run(conn: Any, run_id: str, result: QualityRunResult) -> None:
    conn.execute(
        text(
            """
            INSERT INTO quality_runs (id, tool, status, dataset, score, checks_passed, checks_failed, details, created_at)
            VALUES (:id, :tool, :status, :dataset, :score, :checks_passed, :checks_failed, :details, :created_at)
            """
        ),
        {
            "id": run_id,
            "tool": result.tool,
            "status": result.status,
            "dataset": result.dataset,
            "score": result.score,
            "checks_passed": result.checks_passed,
            "checks_failed": result.checks_failed,
            "details": json.dumps(result.details),
            "created_at": datetime.utcnow(),
        },
    )
    for idx, violation in enumerate(result.violations, start=1):
        conn.execute(
            text(
                """
                INSERT INTO quality_violations (id, run_id, dataset, rule_name, severity, message, resolved, created_at)
                VALUES (:id, :run_id, :dataset, :rule_name, :severity, :message, :resolved, :created_at)
                """
            ),
            {
                "id": f"{run_id}-v{idx}",
                "run_id": run_id,
                "dataset": violation.dataset,
                "rule_name": violation.rule_name,
                "severity": violation.severity,
                "message": violation.message,
                "resolved": False,
                "created_at": datetime.utcnow(),
            },
        )


def replace_pii_findings(conn: Any, findings: list[PiiFinding]) -> None:
    conn.execute(text("DELETE FROM pii_findings"))
    for idx, finding in enumerate(findings, start=1):
        conn.execute(
            text(
                """
                INSERT INTO pii_findings (id, dataset, column_name, entity_type, confidence, sample_value, source, created_at)
                VALUES (:id, :dataset, :column_name, :entity_type, :confidence, :sample_value, :source, :created_at)
                """
            ),
            {
                "id": f"pii-{idx}",
                "dataset": finding.dataset,
                "column_name": finding.column_name,
                "entity_type": finding.entity_type,
                "confidence": finding.confidence,
                "sample_value": finding.sample_value[:255],
                "source": finding.source,
                "created_at": datetime.utcnow(),
            },
        )


def upsert_control(
    conn: Any,
    control_name: str,
    status: str,
    score: float,
    evidence_ref: str,
    details: dict[str, Any],
    framework: str = "GDPR",
) -> None:
    conn.execute(
        text(
            """
            DELETE FROM compliance_controls
            WHERE control_name = :control_name
            """
        ),
        {"control_name": control_name},
    )
    conn.execute(
        text(
            """
            INSERT INTO compliance_controls (id, control_name, framework, status, score, evidence_ref, details, created_at)
            VALUES (:id, :control_name, :framework, :status, :score, :evidence_ref, :details, :created_at)
            """
        ),
        {
            "id": f"ctrl-{abs(hash(control_name))}",
            "control_name": control_name,
            "framework": framework,
            "status": status,
            "score": score,
            "evidence_ref": evidence_ref,
            "details": json.dumps(details),
            "created_at": datetime.utcnow(),
        },
    )


def insert_audit_event(conn: Any, event_type: str, entity_id: str, details: dict[str, Any], actor: str = "system") -> None:
    conn.execute(
        text(
            """
            INSERT INTO audit_events (id, event_type, actor, entity_id, details, created_at)
            VALUES (:id, :event_type, :actor, :entity_id, :details, :created_at)
            """
        ),
        {
            "id": f"audit-{event_type}-{datetime.utcnow().timestamp()}",
            "event_type": event_type,
            "actor": actor,
            "entity_id": entity_id,
            "details": json.dumps(details),
            "created_at": datetime.utcnow(),
        },
    )


def insert_benchmark_result(conn: Any, result: BenchmarkResult) -> None:
    conn.execute(text("DELETE FROM benchmark_results"))
    conn.execute(
        text(
            """
            INSERT INTO benchmark_results
            (id, scenario_name, baseline_minutes, governed_minutes, improvement_percent, notes, created_at)
            VALUES (:id, :scenario_name, :baseline_minutes, :governed_minutes, :improvement_percent, :notes, :created_at)
            """
        ),
        {
            "id": f"benchmark-{datetime.utcnow().timestamp()}",
            "scenario_name": result.scenario_name,
            "baseline_minutes": result.baseline_minutes,
            "governed_minutes": result.governed_minutes,
            "improvement_percent": result.improvement_percent,
            "notes": json.dumps(result.notes),
            "created_at": datetime.utcnow(),
        },
    )


def upsert_catalog_asset(
    conn: Any, asset_name: str, dataset: str, owner: str, trust_status: str, amundsen_url: str, tags: dict[str, Any]
) -> None:
    conn.execute(text("DELETE FROM catalog_assets WHERE asset_name = :asset_name"), {"asset_name": asset_name})
    conn.execute(
        text(
            """
            INSERT INTO catalog_assets (id, asset_name, dataset, owner, trust_status, amundsen_url, tags, created_at)
            VALUES (:id, :asset_name, :dataset, :owner, :trust_status, :amundsen_url, :tags, :created_at)
            """
        ),
        {
            "id": f"asset-{abs(hash(asset_name))}",
            "asset_name": asset_name,
            "dataset": dataset,
            "owner": owner,
            "trust_status": trust_status,
            "amundsen_url": amundsen_url,
            "tags": json.dumps(tags),
            "created_at": datetime.utcnow(),
        },
    )
