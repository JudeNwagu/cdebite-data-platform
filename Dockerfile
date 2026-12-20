
FROM apache/airflow:3.3.2

USER root

RUN mkdir -p /opt/cdebite \
    && chown airflow:0 /opt/cdebite

USER airflow

WORKDIR /opt/cdebite

ENV UV_PROJECT_ENVIRONMENT=/opt/cdebite/.venv \
    UV_PYTHON_DOWNLOADS=never \
    UV_LINK_MODE=copy \
    PYTHONUNBUFFERED=1

COPY --chown=airflow:0 pyproject.toml uv.lock ./

RUN uv sync --locked --no-dev --no-install-project

COPY --chown=airflow:0 extraction/ ./extraction/
COPY --chown=airflow:0 dags/ ./dags/
COPY --chown=airflow:0 dbt_project/ ./dbt_project/
COPY --chown=airflow:0 dbt_project/profiles.example.yml ./dbt_project/profiles.yml
COPY --chown=airflow:0 tests/ ./tests/

WORKDIR /opt/airflow
