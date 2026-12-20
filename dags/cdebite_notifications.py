
"""Reusable Airflow failure notifications for CDEBite."""

from airflow.providers.smtp.notifications.smtp import SmtpNotifier


def build_failure_notifier() -> SmtpNotifier:
    """Create an SMTP notifier for terminal task failures."""
    return SmtpNotifier(
        smtp_conn_id="email_con",
        to="{{ conn.email_con.login }}",
        subject=(
            "CDEBite ALERT - Task Failed: "
            "{{ dag.dag_id }} / {{ task.task_id }}"
        ),
        html_content="""
        <h2>CDEBite Data Platform - Failure Alert</h2>

        <p>An Airflow task has entered a failed state.</p>

        <table border="1" cellpadding="8" cellspacing="0">
            <tr>
                <th>DAG ID</th>
                <td>{{ dag.dag_id }}</td>
            </tr>
            <tr>
                <th>Task ID</th>
                <td>{{ task.task_id }}</td>
            </tr>
            <tr>
                <th>Run ID</th>
                <td>{{ run_id }}</td>
            </tr>
            <tr>
                <th>Attempt</th>
                <td>{{ ti.try_number }}</td>
            </tr>
            <tr>
                <th>Environment</th>
                <td>Local Capstone Development</td>
            </tr>
        </table>

        <h3>Recommended actions</h3>

        <ol>
            <li>Open the Airflow dashboard.</li>
            <li>Locate the affected DAG and task run.</li>
            <li>Inspect the task execution logs.</li>
            <li>Identify and resolve the failure.</li>
            <li>Verify recovery before resuming processing.</li>
        </ol>

        <p>
            <a href="{{ ti.log_url }}">View task execution logs</a>
        </p>

        <p>This is an automated CDEBite monitoring notification.</p>
        """,
    )
