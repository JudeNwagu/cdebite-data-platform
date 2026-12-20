"""Verify SMTP email delivery through Airflow."""

import pendulum
from airflow.providers.smtp.operators.smtp import EmailOperator
from airflow.sdk import DAG


with DAG(
    dag_id="cdebite_smtp_diagnostic",
    description="Verify CDEBite SMTP notification delivery",
    start_date=pendulum.datetime(2026, 12, 19, tz="UTC"),
    schedule=None,
    catchup=False,
    max_active_runs=1,
    is_paused_upon_creation=True,
    tags=["cdebite", "diagnostic"],
) as dag:

    send_test_email = EmailOperator(
        task_id="send_test_email",
        conn_id="email_con",
        to="{{ conn.email_con.login }}",
        subject="CDEBite - Airflow SMTP Verification",
        html_content="""
        <h2>CDEBite Data Platform</h2>
        <p>This email verifies SMTP delivery through Airflow.</p>
        <p>DAG: {{ dag.dag_id }}</p>
        <p>Task: {{ task.task_id }}</p>
        <p>Run ID: {{ run_id }}</p>
        <p>Environment: Local Capstone Development</p>
        """,
        retries=0,
        do_xcom_push=False,
    )