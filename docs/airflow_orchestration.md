# CDEBite — Airflow Orchestration and Docker Deployment

## 1. Overview

Apache Airflow orchestrates the CDEBite data engineering pipeline, coordinating ingestion from PostgreSQL, AWS S3 and Google Sheets, loading raw data into Snowflake, and executing dbt transformations and data quality tests.

The orchestration implementation reuses the existing Python ingestion and warehouse loading modules rather than duplicating their business logic inside DAG files.

## 2. Technology Stack

| Component | Technology |
|---|---|
| Orchestration | Apache Airflow 3.3.2 |
| Executor | LocalExecutor |
| Metadata database | PostgreSQL 16 |
| Containerisation | Docker |
| Service management | Docker Compose |
| Custom image | cdebite-airflow:0.2.0 |
| Container Python | Python 3.13.15 |
| Dependency management | uv |
| Data warehouse | Snowflake |
| Transformation | dbt-core 1.12.8 |
| Snowflake adapter | dbt-snowflake 1.12.6 |
| Failure notifications | SMTP through Gmail |

## 3. Deployment Architecture

The local Docker Compose deployment contains:

- Airflow API server
- Airflow scheduler
- Airflow DAG processor
- PostgreSQL metadata database
- Airflow database initialisation service
- Airflow permissions initialisation service

The initialisation services are one-time services and are expected to exit successfully.

LocalExecutor was selected to reduce resource requirements and operational complexity for the local development environment. A separate Celery worker, Redis broker and triggerer are not required by the current pipeline.

Named Docker volumes preserve Airflow metadata, authentication configuration and task logs.

## 4. Main Pipeline DAG

DAG identifier: `cdebite_data_pipeline`

| Configuration | Value |
|---|---|
| Schedule | 0 2 * * * |
| Timezone | UTC |
| Catchup | Disabled |
| Maximum active DAG runs | 1 |
| Maximum active tasks | 2 |
| Task retries | 2 |
| Initial retry delay | 5 minutes |
| Exponential retry backoff | Enabled |
| Maximum retry delay | 20 minutes |
| Task execution timeout | 60 minutes |

The daily schedule corresponds to 02:00 UTC or 03:00 WAT. This schedule is a project configuration decision rather than a confirmed business requirement.

### Task Dependencies

```mermaid
flowchart TD
    A[ingest_postgres] --> D[load_snowflake]
    B[ingest_s3] --> D
    C[ingest_google_sheets] --> D
    D --> E[dbt_build]
```

The three ingestion tasks are independent and may execute concurrently, subject to the configured task concurrency limit.

Snowflake loading begins only after all three ingestion tasks succeed. The dbt build begins only after successful warehouse loading.

BashOperator executes the existing Python command-line modules and dbt commands using the isolated project environment inside the custom Docker image.

## 5. Incremental Processing and Idempotency

The pipeline uses different change detection strategies for each source.

- PostgreSQL: persistent checkpoints, watermark-based extraction, snapshot comparison and record-level change detection.
- AWS S3: source content checksums and deterministic destination object paths.
- Google Sheets: content-based snapshot hashing.
- Snowflake: persistent file load manifest and source file checksum verification.

The warehouse loading task executes even when ingestion discovers no new data. This allows the loader to discover previously extracted files that may not have been loaded during an earlier execution.

## 6. Failure Handling

The main DAG uses automatic retries with exponential backoff for transient failures.

A reusable SMTP failure notifier sends an email when a task reaches terminal failure.

Two manually triggered diagnostic DAGs were implemented:

- `cdebite_smtp_diagnostic`: verifies email delivery.
- `cdebite_failure_diagnostic`: verifies retry behaviour and terminal failure notification.

The controlled failure diagnostic executed three attempts, consisting of the initial attempt and two retries. One terminal failure email was received.

The diagnostic failure does not modify source or warehouse data.

## 7. Security and Credential Management

Sensitive configuration is supplied at runtime rather than embedded in the Docker image.

The implementation uses:

- Git-ignored local environment files.
- Read-only credential file mounts.
- AWS Systems Manager Parameter Store for source PostgreSQL credentials.
- Google Sheets service account authentication.
- Separate Snowflake ingestion and transformation service identities.
- Encrypted Snowflake private keys.
- Airflow Fernet encryption for stored connection credentials.

The runtime wrapper prepares temporary private key files with restrictive Linux file permissions and removes them when the command finishes normally or returns a non-zero exit code.

The Docker build context excludes local credential files, private keys and environment files.

This is a local development security configuration. Production deployment would require stronger centralised secret management, workload isolation and operational controls.

## 8. Execution Evidence

Two successful end-to-end pipeline executions were completed on 20 December 2026.

| Execution | Type | Duration | Successful tasks |
|---|---|---|---|
| First | Scheduled | 13m 07s | 5/5 |
| Second | Manual | 17m 26s | 5/5 |

The second execution verified repeated processing of unchanged source data.

| Verification | Result |
|---|---|
| PostgreSQL records examined | 39,940 |
| PostgreSQL inserted or updated records | 0 |
| PostgreSQL new raw files | 0 |
| S3 files skipped | 62 |
| S3 new uploads | 0 |
| Google Sheets snapshots skipped | 4 |
| Google Sheets rows validated | 4,379 |
| Snowflake files discovered | 72 |
| Snowflake files skipped | 72 |
| Snowflake new rows loaded | 0 |
| dbt models successfully built | 32 |
| dbt data tests passed | 132 |
| Total successful dbt operations | 164 |
| dbt errors and warnings | 0 |

## 9. Independent Warehouse Reconciliation

Following the second execution, all 12 RAW tables were independently reconciled against the Snowflake file load manifest.

| Source | Entities | RAW records |
|---|---:|---:|
| PostgreSQL | 6 | 73,851 |
| AWS S3 | 2 | 157,563 |
| Google Sheets | 4 | 4,379 |
| Total | 12 | 235,793 |

The manifest contained 72 loaded files and 235,793 expected and loaded records.

Every RAW table returned a record-count difference of zero.

## 10. Operational Incident and Recovery

Following an unexpected system shutdown, the Airflow API server became inaccessible.

Inspection identified a missing Docker network attachment, failed PostgreSQL hostname resolution and an inactive host port binding.

The affected API server container was recreated using the existing Docker image and Compose configuration.

Subsequent checks confirmed:

- Restored Docker network membership.
- Successful PostgreSQL hostname resolution.
- Restored localhost port binding.
- Healthy metadata database, scheduler and DAG processor.
- Successful browser access and subsequent pipeline execution.

The underlying cause of the lost network attachment was not conclusively established.

## 11. Known Limitations

- The deployment runs locally and depends on Docker Desktop and the availability of the host computer.
- Live repeated-run testing demonstrated idempotency for unchanged inputs. All possible changed-data, deletion and concurrent execution scenarios have not been verified.
- PostgreSQL incremental extraction uses a finite watermark overlap window.
- Content-based snapshot handling has limitations when historical content reappears after an intervening change.
- Local runtime environment variables and mounted credentials require stronger protection in a production environment.
- Temporary private key cleanup following forced process termination has not been verified.
- Record-count reconciliation does not establish complete field-level equality.
- The custom Docker image has not undergone a comprehensive vulnerability scan.
- The cause of automatic restart behaviour in the separate bootcamp Docker environment remains unconfirmed.

## 12. Implementation Status

The Airflow orchestration, Docker deployment, scheduled and manual execution, retry behaviour, failure notifications and repeated-run warehouse reconciliation have been implemented and verified within the local development scope.

Automated CI checks and Docker registry publication are subsequent implementation stages.