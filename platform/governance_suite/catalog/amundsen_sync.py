from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from sqlalchemy import text

from governance_suite.config import Settings
from governance_suite.db import insert_audit_event, upsert_catalog_asset


def sync_catalog_assets(conn: Any, settings: Settings) -> dict[str, int]:
    latest_quality = conn.execute(
        text("SELECT score FROM quality_runs ORDER BY created_at DESC LIMIT 1")
    ).scalar()
    trust_status = "trusted" if (latest_quality or 0) >= 0.9 else "review"

    upsert_catalog_asset(
        conn,
        asset_name="fct_orders",
        dataset="analytics.fct_orders",
        owner="data-analytics",
        trust_status=trust_status,
        amundsen_url=f"{settings.amundsen_base_url}/table_detail/analytics/fct_orders",
        tags={"domain": "ecommerce", "quality_score": latest_quality or 0},
    )
    upsert_catalog_asset(
        conn,
        asset_name="dim_customers",
        dataset="analytics.dim_customers",
        owner="customer-analytics",
        trust_status=trust_status,
        amundsen_url=f"{settings.amundsen_base_url}/table_detail/analytics/dim_customers",
        tags={"domain": "ecommerce", "contains_pii": True},
    )
    _write_amundsen_seed(settings)
    insert_audit_event(conn, "catalog_synced", "catalog_assets", {"trust_status": trust_status})
    return {"assets_synced": 2}


def _write_amundsen_seed(settings: Settings) -> None:
    output_dir = Path("catalog") / "ingestion"
    output_dir.mkdir(parents=True, exist_ok=True)
    payload = [
        {
            "database": "analytics",
            "cluster": "gold",
            "schema": "public",
            "table": "fct_orders",
            "description": "Curated orders fact table with governance quality indicators",
        },
        {
            "database": "analytics",
            "cluster": "gold",
            "schema": "public",
            "table": "dim_customers",
            "description": "Customer dimension with controlled PII exposure",
        },
    ]
    (output_dir / "assets_seed.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")
