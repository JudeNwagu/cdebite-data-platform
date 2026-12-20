
"""Orchestrate the CDEBite end-to-end data platform."""

from datetime import timedelta

import pendulum
from airflow.providers.standard.operators.bash import BashOperator
from airflow.sdk import DAG
from cdebite_notifications import build_failure_notifier


PROJECT_DIR = "/opt/cdebite"
PYTHON = f"{PROJECT_DIR}/.venv/bin/python"
DBT = f"{PROJECT_DIR}/.venv/bin/dbt"
DBT_PROJECT_DIR = f"{PROJECT_DIR}/dbt_project"


DEFAULT_ARGS = {
    "owner": "cdebite",
    "retries": 2,
    "retry_delay": timedelta(minutes=5),
    "retry_exponential_backoff": True,
    "max_retry_delay": timedelta(minutes=20),
    "execution_timeout": timedelta(minutes=60),
    "on_failure_callback": build_failure_notifier(),
}


DAG_DOCUMENTATION = """
# CDEBite Data Pipeline

Orchestrates ingestion from PostgreSQL, AWS S3 and Google Sheets,
loads raw Parquet data into Snowflake, and executes dbt models
and data quality tests.

## Execution sequence

1. Extract data from the three independent source systems.
2. Load discovered raw Parquet files into Snowflake.
3. Build staging, intermediate and dimensional models.
4. Execute dbt data quality tests.

## Reliability

- Incremental PostgreSQL extraction with persistent checkpoints.
- Content-based ingestion controls for S3 and Google Sheets.
- Snowflake file-loading manifest for duplicate-load prevention.
- Restricted service identities for loading and transformation.
- Task retries with exponential backoff.
- Automated SMTP notifications for terminal task failures.
- One active DAG run at a time.

## Schedule

Daily at 02:00 UTC, with historical catchup disabled.
"""


with DAG(
    dag_id="cdebite_data_pipeline",
    description="End-to-end CDEBite ingestion and transformation",
    default_args=DEFAULT_ARGS,
    start_date=pendulum.datetime(2026, 12, 19, tz="UTC"),
    schedule="0 2 * * *",
    catchup=False,
    max_active_runs=1,
    max_active_tasks=2,
    is_paused_upon_creation=True,
    doc_md=DAG_DOCUMENTATION,
    tags=[
        "cdebite",
        "data-engineering",
        "snowflake",
        "dbt",
    ],
) as dag:

    ingest_postgres = BashOperator(
        task_id="ingest_postgres",
        bash_command=(
            f"{PYTHON} -m extraction.ingest_postgres_incremental "
            "--all --apply"
        ),
        cwd=PROJECT_DIR,
        do_xcom_push=False,
        skip_on_exit_code=None,
    )

    ingest_s3 = BashOperator(
        task_id="ingest_s3",
        bash_command=(
            f"{PYTHON} -m extraction.ingest_s3 --all"
        ),
        cwd=PROJECT_DIR,
        do_xcom_push=False,
        skip_on_exit_code=None,
    )

    ingest_google_sheets = BashOperator(
        task_id="ingest_google_sheets",
        bash_command=(
            f"{PYTHON} -m extraction.ingest_google_sheets --all"
        ),
        cwd=PROJECT_DIR,
        do_xcom_push=False,
        skip_on_exit_code=None,
    )

    load_snowflake = BashOperator(
        task_id="load_snowflake",
        bash_command=(
            f"{PYTHON} -m extraction.runtime ingest -- "
            f"{PYTHON} -m extraction.load_all_snowflake --all"
        ),
        cwd=PROJECT_DIR,
        do_xcom_push=False,
        skip_on_exit_code=None,
    )

    dbt_build = BashOperator(
        task_id="dbt_build",
        bash_command=(
            f"{PYTHON} -m extraction.runtime transform -- "
            f"{DBT} build "
            f"--project-dir {DBT_PROJECT_DIR} "
            f"--profiles-dir {DBT_PROJECT_DIR}"
        ),
        cwd=PROJECT_DIR,
        do_xcom_push=False,
        skip_on_exit_code=None,
    )

    [
        ingest_postgres,
        ingest_s3,
        ingest_google_sheets,
    ] >> load_snowflake >> dbt_build
