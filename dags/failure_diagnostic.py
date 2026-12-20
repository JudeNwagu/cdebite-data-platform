
# Verify automatic retries and terminal failure notifications.

from datetime import timedelta

import pendulum
from airflow.providers.standard.operators.bash import BashOperator
from airflow.sdk import DAG
from cdebite_notifications import build_failure_notifier


with DAG(
    dag_id="cdebite_failure_diagnostic",
    description="Controlled retry and failure notification test",
    start_date=pendulum.datetime(2026, 12, 20, tz="UTC"),
    schedule=None,
    catchup=False,
    max_active_runs=1,
    is_paused_upon_creation=True,
    tags=["cdebite", "diagnostic", "monitoring"],
) as dag:

    intentional_failure = BashOperator(
        task_id="intentional_failure",
        bash_command=(
            'echo "Controlled diagnostic failure - no data affected"; '
            "exit 1"
        ),
        retries=2,
        retry_delay=timedelta(seconds=15),
        retry_exponential_backoff=False,
        execution_timeout=timedelta(minutes=2),
        on_failure_callback=build_failure_notifier(),
        do_xcom_push=False,
        skip_on_exit_code=None,
    )
