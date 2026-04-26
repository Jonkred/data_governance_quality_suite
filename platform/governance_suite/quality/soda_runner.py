from __future__ import annotations

from pathlib import Path

import pandas as pd
from sqlalchemy.engine.url import make_url

from governance_suite.config import Settings
from governance_suite.contracts import QualityRunResult, QualityViolation


def run_soda_checks(conn, settings: Settings, dataset_name: str = "raw_orders") -> QualityRunResult:
    checks_file = Path(__file__).with_name("soda_checks.yml")
    df = pd.read_sql(f"SELECT * FROM {dataset_name}", conn)
    if "postgresql" not in settings.database_url:
        return _fallback_result(df, checks_file, dataset_name)

    # Prefer official Soda scan. Fall back to deterministic checks for portability.
    try:
        from soda.scan import Scan

        db_url = make_url(settings.database_url)

        scan = Scan()
        scan.set_data_source_name("postgres")
        scan.add_sodacl_yaml_file(str(checks_file))
        scan.add_variables({"schema": "public"})
        scan.add_configuration_yaml_str(
            f"""
data_source postgres:
  type: postgres
  connection:
    host: {db_url.host}
    port: {db_url.port or 5432}
    username: {db_url.username}
    password: {db_url.password}
    database: {db_url.database}
"""
        )
        scan.execute()
        logs_text = scan.get_logs_text()
        has_failures = "FAIL" in logs_text.upper()
        score = 0.75 if has_failures else 1.0
        violations = (
            [QualityViolation(dataset=dataset_name, rule_name="soda_scan", severity="medium", message="Soda scan reported failures")]
            if has_failures
            else []
        )
        checks_passed = 4 if not has_failures else 3
        checks_failed = 0 if not has_failures else 1
        return QualityRunResult(
            tool="soda",
            dataset=dataset_name,
            status="failed" if has_failures else "success",
            score=score,
            checks_passed=checks_passed,
            checks_failed=checks_failed,
            details={"checks_file": str(checks_file), "engine": "soda-core", "log_excerpt": logs_text[-400:]},
            violations=violations,
        )
    except Exception:
        return _fallback_result(df, checks_file, dataset_name)


def _fallback_result(df: pd.DataFrame, checks_file: Path, dataset_name: str) -> QualityRunResult:
    checks = {
        "row_count_positive": bool(len(df) > 0),
        "missing_order_id": bool(df["order_id"].isna().sum() == 0),
        "duplicate_order_id": bool(df["order_id"].duplicated().sum() == 0),
        "non_negative_sales": bool((df["sales"] >= 0).all()),
        "discount_range": bool(((df["discount"] >= 0) & (df["discount"] <= 1)).all()),
    }
    violations = [
        QualityViolation(
            dataset=dataset_name,
            rule_name=rule_name,
            severity="medium",
            message=f"Soda fallback check failed: {rule_name}",
        )
        for rule_name, status in checks.items()
        if not status
    ]
    passed = sum(1 for ok in checks.values() if ok)
    failed = len(checks) - passed
    return QualityRunResult(
        tool="soda",
        dataset=dataset_name,
        status="success" if failed == 0 else "failed",
        score=round(passed / len(checks), 4),
        checks_passed=passed,
        checks_failed=failed,
        details={"engine": "fallback", "checks": checks, "checks_file": str(checks_file)},
        violations=violations,
    )
