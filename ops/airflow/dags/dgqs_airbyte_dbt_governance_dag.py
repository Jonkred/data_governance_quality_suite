"""
Example DAG: Airbyte -> dbt -> DGQS governance-only checks.

Before enabling in production, configure Airflow Variables:
- AIRBYTE_CONNECTION_ID
- DBT_PROJECT_DIR
- DBT_TARGET (optional, defaults to "prod")
- DGQS_REPO_DIR
- DGQS_DATABASE_URL
"""

from __future__ import annotations

from airflow import DAG
from airflow.operators.bash import BashOperator
from airflow.operators.empty import EmptyOperator
from pendulum import datetime

try:
    from airflow.providers.airbyte.operators.airbyte import AirbyteTriggerSyncOperator

    AIRBYTE_PROVIDER_AVAILABLE = True
except Exception:
    AIRBYTE_PROVIDER_AVAILABLE = False


with DAG(
    dag_id="dgqs_airbyte_dbt_governance",
    description="Runs governance-only controls after Airbyte + dbt",
    start_date=datetime(2025, 1, 1),
    schedule="0 */6 * * *",
    catchup=False,
    tags=["governance", "quality", "dbt", "airbyte"],
) as dag:
    start = EmptyOperator(task_id="start")

    if AIRBYTE_PROVIDER_AVAILABLE:
        airbyte_sync = AirbyteTriggerSyncOperator(
            task_id="airbyte_sync_raw",
            airbyte_conn_id="airbyte_default",
            connection_id="{{ var.value.AIRBYTE_CONNECTION_ID }}",
            asynchronous=False,
            timeout=3600,
            wait_seconds=20,
        )
    else:
        airbyte_sync = BashOperator(
            task_id="airbyte_sync_placeholder",
            bash_command=(
                "echo 'airflow-provider-airbyte not installed. "
                "Replace this task with your Airbyte trigger.'"
            ),
        )

    dbt_build = BashOperator(
        task_id="dbt_build",
        bash_command=(
            "cd {{ var.value.DBT_PROJECT_DIR }} && "
            "dbt build --target {{ var.value.DBT_TARGET | default('prod', true) }}"
        ),
    )

    dbt_test = BashOperator(
        task_id="dbt_test",
        bash_command=(
            "cd {{ var.value.DBT_PROJECT_DIR }} && "
            "dbt test --target {{ var.value.DBT_TARGET | default('prod', true) }}"
        ),
    )

    dgqs_governance_only = BashOperator(
        task_id="dgqs_governance_only",
        bash_command=(
            "cd $DGQS_REPO_DIR && "
            "docker compose --profile pipeline run --rm "
            "-e DGQS_DATABASE_URL=$DGQS_DATABASE_URL "
            "platform python run_governance_only.py --skip-benchmark"
        ),
        env={
            "DGQS_REPO_DIR": "{{ var.value.DGQS_REPO_DIR }}",
            "DGQS_DATABASE_URL": "{{ var.value.DGQS_DATABASE_URL }}",
        },
    )

    end = EmptyOperator(task_id="end")

    start >> airbyte_sync >> dbt_build >> dbt_test >> dgqs_governance_only >> end
