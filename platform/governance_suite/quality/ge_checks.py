from __future__ import annotations

import pandas as pd

from governance_suite.contracts import QualityRunResult, QualityViolation


def run_ge_checks(df: pd.DataFrame, dataset_name: str = "raw_orders") -> QualityRunResult:
    checks = []
    violations: list[QualityViolation] = []

    # Great Expectations-style checks implemented through GE API when available, fallback to deterministic checks.
    try:
        import great_expectations as gx

        context = gx.get_context(mode="ephemeral")
        datasource = context.data_sources.add_pandas(name="pandas_source")
        asset = datasource.add_dataframe_asset(name="orders_asset")
        batch_def = asset.add_batch_definition_whole_dataframe("orders_batch")
        batch = batch_def.get_batch(batch_parameters={"dataframe": df})
        validator = batch.get_validator()

        expectations = [
            validator.expect_column_values_to_not_be_null("order_id"),
            validator.expect_column_values_to_be_unique("order_id"),
            validator.expect_column_values_to_be_between("sales", min_value=0),
            validator.expect_column_values_to_be_between("quantity", min_value=1),
            validator.expect_column_values_to_be_between("discount", min_value=0, max_value=1),
        ]
        checks = [bool(res.success) for res in expectations]
        for idx, result in enumerate(expectations, start=1):
            if not result.success:
                violations.append(
                    QualityViolation(
                        dataset=dataset_name,
                        rule_name=f"ge_expectation_{idx}",
                        severity="high",
                        message=str(result.result),
                    )
                )
    except Exception:
        checks = [
            df["order_id"].notna().all(),
            df["order_id"].is_unique,
            (df["sales"] >= 0).all(),
            (df["quantity"] >= 1).all(),
            ((df["discount"] >= 0) & (df["discount"] <= 1)).all(),
        ]
        if not checks[0]:
            violations.append(
                QualityViolation(dataset=dataset_name, rule_name="order_id_not_null", severity="high", message="Null order_id found")
            )
        if not checks[1]:
            violations.append(
                QualityViolation(
                    dataset=dataset_name, rule_name="order_id_unique", severity="high", message="Duplicate order_id detected"
                )
            )
        if not checks[2]:
            violations.append(
                QualityViolation(dataset=dataset_name, rule_name="sales_non_negative", severity="medium", message="Negative sales detected")
            )
        if not checks[3]:
            violations.append(
                QualityViolation(dataset=dataset_name, rule_name="quantity_positive", severity="medium", message="Invalid quantity found")
            )
        if not checks[4]:
            violations.append(
                QualityViolation(
                    dataset=dataset_name, rule_name="discount_range", severity="low", message="Discount outside [0,1] range"
                )
            )

    passed = sum(1 for item in checks if item)
    failed = len(checks) - passed
    score = round(passed / len(checks), 4) if checks else 0.0
    return QualityRunResult(
        tool="great_expectations",
        dataset=dataset_name,
        status="success" if failed == 0 else "failed",
        score=score,
        checks_passed=passed,
        checks_failed=failed,
        details={"mode": "ge_ephemeral_or_fallback", "total_checks": len(checks)},
        violations=violations,
    )
