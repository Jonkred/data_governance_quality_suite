from __future__ import annotations

from datetime import datetime

from prefect import flow, get_run_logger, task

from governance_suite.catalog.amundsen_sync import sync_catalog_assets
from governance_suite.compliance.gdpr import refresh_data_inventory, run_retention_policy, update_gdpr_controls
from governance_suite.compliance.pii_scanner import scan_dataframe_for_pii
from governance_suite.config import Settings
from governance_suite.contracts import PipelineEvent
from governance_suite.data.dbt_runner import run_dbt_build
from governance_suite.data.ingestion import ingest_public_dataset, load_orders_dataframe
from governance_suite.db import (
    ensure_schema,
    insert_benchmark_result,
    insert_pipeline_event,
    insert_quality_run,
    replace_pii_findings,
    session,
)
from governance_suite.evidence.benchmark import run_incident_benchmark
from governance_suite.quality.ge_checks import run_ge_checks
from governance_suite.quality.soda_runner import run_soda_checks


@task
def bootstrap_schema_task(settings: Settings) -> None:
    ensure_schema(settings)


@task
def ingest_task(settings: Settings) -> dict[str, int]:
    with session(settings) as conn:
        insert_pipeline_event(conn, PipelineEvent(event_type="ingestion", status="started"))
        stats = ingest_public_dataset(conn, settings)
        insert_pipeline_event(conn, PipelineEvent(event_type="ingestion", status="success", payload=stats))
        return stats


@task
def dbt_task(settings: Settings) -> dict[str, str]:
    return run_dbt_build(settings)


@task
def quality_task(settings: Settings) -> dict[str, float]:
    with session(settings) as conn:
        df = load_orders_dataframe(conn)
        ge_result = run_ge_checks(df, "raw_orders")
        soda_result = run_soda_checks(conn, settings, "raw_orders")

        ge_run_id = f"ge-{datetime.utcnow().timestamp()}"
        soda_run_id = f"soda-{datetime.utcnow().timestamp()}"
        insert_quality_run(conn, ge_run_id, ge_result)
        insert_quality_run(conn, soda_run_id, soda_result)

        quality_score = round((ge_result.score + soda_result.score) / 2, 4)
        insert_pipeline_event(
            conn,
            PipelineEvent(
                event_type="quality_checks",
                status="success" if ge_result.status == soda_result.status == "success" else "failed",
                payload={
                    "ge_score": ge_result.score,
                    "soda_score": soda_result.score,
                    "quality_score": quality_score,
                },
            ),
        )
        return {"ge_score": ge_result.score, "soda_score": soda_result.score, "quality_score": quality_score}


@task
def pii_task(settings: Settings) -> dict[str, int]:
    with session(settings) as conn:
        df = load_orders_dataframe(conn)
        findings = scan_dataframe_for_pii(df, "raw_orders")
        replace_pii_findings(conn, findings)
        insert_pipeline_event(
            conn,
            PipelineEvent(event_type="pii_scan", status="success", payload={"findings_count": len(findings)}),
        )
        return {"findings_count": len(findings)}


@task
def compliance_task(settings: Settings, pii_count: int, quality_score: float) -> dict:
    with session(settings) as conn:
        inventory = refresh_data_inventory(conn)
        retention = run_retention_policy(conn, settings)
        posture = update_gdpr_controls(conn, pii_findings_count=pii_count, quality_score=quality_score)
        payload = {"inventory": inventory, "retention": retention, "posture": posture}
        insert_pipeline_event(conn, PipelineEvent(event_type="gdpr_workflows", status="success", payload=payload))
        return payload


@task
def catalog_task(settings: Settings) -> dict[str, int]:
    with session(settings) as conn:
        result = sync_catalog_assets(conn, settings)
        insert_pipeline_event(conn, PipelineEvent(event_type="catalog_sync", status="success", payload=result))
        return result


@task
def benchmark_task(settings: Settings) -> dict[str, float]:
    result = run_incident_benchmark(settings)
    with session(settings) as conn:
        insert_benchmark_result(conn, result)
        insert_pipeline_event(
            conn,
            PipelineEvent(
                event_type="benchmark",
                status="success",
                payload={
                    "baseline_minutes": result.baseline_minutes,
                    "governed_minutes": result.governed_minutes,
                    "improvement_percent": result.improvement_percent,
                },
            ),
        )
    return result.model_dump()


@flow(name="data-governance-quality-suite")
def run_governance_suite() -> dict:
    logger = get_run_logger()
    settings = Settings()

    bootstrap_schema_task(settings)
    ingest_stats = ingest_task(settings)
    dbt_status = dbt_task(settings)
    quality_stats = quality_task(settings)
    pii_stats = pii_task(settings)
    compliance_stats = compliance_task(settings, pii_stats["findings_count"], quality_stats["quality_score"])
    catalog_stats = catalog_task(settings)
    benchmark_stats = benchmark_task(settings)

    summary = {
        "ingest": ingest_stats,
        "dbt": dbt_status,
        "quality": quality_stats,
        "pii": pii_stats,
        "compliance": compliance_stats,
        "catalog": catalog_stats,
        "benchmark": benchmark_stats,
    }
    logger.info("Governance suite completed: %s", summary)
    return summary


@flow(name="data-governance-quality-suite-governance-only")
def run_governance_only_suite(skip_catalog: bool = False, skip_benchmark: bool = False) -> dict:
    """
    Governance-only execution path for environments where ingestion and dbt are
    orchestrated externally (e.g., Airflow + Airbyte + dbt).
    """
    logger = get_run_logger()
    settings = Settings()

    bootstrap_schema_task(settings)
    quality_stats = quality_task(settings)
    pii_stats = pii_task(settings)
    compliance_stats = compliance_task(settings, pii_stats["findings_count"], quality_stats["quality_score"])

    summary: dict[str, dict] = {
        "quality": quality_stats,
        "pii": pii_stats,
        "compliance": compliance_stats,
    }

    if skip_catalog:
        summary["catalog"] = {"status": "skipped"}
    else:
        summary["catalog"] = catalog_task(settings)

    if skip_benchmark:
        summary["benchmark"] = {"status": "skipped"}
    else:
        summary["benchmark"] = benchmark_task(settings)

    logger.info("Governance-only suite completed: %s", summary)
    return summary


if __name__ == "__main__":
    run_governance_suite()
