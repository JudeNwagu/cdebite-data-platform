# Registry-Based Airflow Deployment and Integration Verification

## 1. Overview

The CDEBite data platform was initially developed and tested using a locally built Docker image. Following the implementation of GitHub Actions CI/CD, an image published to Docker Hub was independently retrieved, deployed and tested against the existing data platform.

The objective was to demonstrate that the automated image publication process produces an application image capable of executing the complete data engineering pipeline.

Integration verification was performed on December 22, 2026.

## 2. Configurable Image Selection

The Docker Compose configuration supports image selection through the `CDEBITE_AIRFLOW_IMAGE` environment variable:

```yaml
image: "${CDEBITE_AIRFLOW_IMAGE:-cdebite-airflow:0.2.0}"
```

When the variable is not defined, Docker Compose uses the existing local image.

When the variable is defined, Docker Compose uses the specified registry image.

This configuration applies to the shared Airflow service definition and the permissions service.

## 3. Verified Registry Image

- Registry: Docker Hub
- Repository: `judoski366/cdebite-airflow`
- Source commit: `cd5d32d97b1c8a05ce2cdcc755fa422758dfc500`
- Platform: `linux/amd64`
- Airflow version: 3.3.2
- Python version: 3.13.15
- dbt Core version: 1.12.8
- dbt Snowflake adapter version: 1.12.6

Verified image digest:

```text
sha256:2dd2efed1cedee790742726c7e67e417ab91b39ac645d8c05f43b70e88fb8ca9
```

The image was selected by digest rather than the mutable `latest` tag to ensure that the tested image was the intended published artifact.

## 4. Deployment Procedure

The following procedure assumes an existing initialized CDEBite Airflow environment, configured runtime credentials and a locally available registry image.

From the project root in PowerShell, select the verified image:

```powershell
$env:CDEBITE_AIRFLOW_IMAGE = "judoski366/cdebite-airflow@sha256:2dd2efed1cedee790742726c7e67e417ab91b39ac645d8c05f43b70e88fb8ca9"
```

Validate the combined Compose configuration:

```powershell
docker compose --env-file .env.airflow -f docker-compose.yaml -f docker-compose.runtime.yaml config --quiet
```

Inspect the selected images:

```powershell
docker compose --env-file .env.airflow -f docker-compose.yaml -f docker-compose.runtime.yaml config --images
```

Start the existing PostgreSQL metadata container:

```powershell
docker start cdebite-postgres-1
```

Verify database health:

```powershell
docker inspect cdebite-postgres-1 --format '{{.State.Status}} | {{.State.Health.Status}}'
```

Deploy the Airflow API server and DAG processor:

```powershell
docker compose --env-file .env.airflow -f docker-compose.yaml -f docker-compose.runtime.yaml up -d --no-deps --force-recreate --no-build --pull never airflow-apiserver airflow-dag-processor
```

Access the Airflow interface at `http://localhost:8080` and pause the main pipeline before starting the scheduler.

Deploy the scheduler:

```powershell
docker compose --env-file .env.airflow -f docker-compose.yaml -f docker-compose.runtime.yaml up -d --no-deps --force-recreate --no-build --pull never airflow-scheduler
```

Verify running services:

```powershell
docker compose --env-file .env.airflow -f docker-compose.yaml -f docker-compose.runtime.yaml ps
```

Verify the deployed application image IDs:

```powershell
docker inspect cdebite-airflow-apiserver-1 cdebite-airflow-dag-processor-1 cdebite-airflow-scheduler-1 --format '{{.Name}} | {{.Image}}'
```

Unpause the main pipeline after confirming application readiness. Allow any automatically scheduled execution to complete before triggering an additional manual execution.

The existing PostgreSQL container and persistent volumes were retained during the tested deployment.

## 5. Deployment Verification

| Component | Result |
|---|---|
| Docker Compose configuration | Passed |
| PostgreSQL metadata database | Healthy |
| Previous DAG execution history | Preserved |
| Airflow API server | Running |
| Airflow DAG processor | Running |
| Airflow scheduler | Running |
| Scheduler heartbeat | Passed |
| Registry image identity | Verified for all three application services |
| Airflow interface | Accessible |
| Existing DAGs | Visible |

The initialization and permissions containers were retained from the previously initialized environment because the Airflow version remained unchanged.

## 6. Pipeline Execution Evidence

Two complete pipeline executions succeeded using the registry-published image.

### Scheduled Execution

- Run ID: `scheduled__2026-12-22T02:00:00+00:00`
- Status: Success
- dbt results: 164 passed
- Warnings: 0
- Errors: 0
- Skipped: 0

### Manual Execution

- Run ID: `manual__2026-12-22T12:57:21.325833+00:00`
- Status: Success
- Start time: 14:10:20 WAT
- End time: 14:24:23 WAT
- Reported duration: 14 minutes and 2 seconds
- Successful tasks: 5 of 5
- dbt results: 164 passed
- Warnings: 0
- Errors: 0
- Skipped: 0

All five pipeline tasks completed successfully:

- `ingest_postgres`
- `ingest_s3`
- `ingest_google_sheets`
- `load_snowflake`
- `dbt_build`

## 7. Concurrency Control

The manual execution initially remained queued while the scheduled execution was active.

Scheduler heartbeat verification and metadata database inspection confirmed that the scheduler was functioning.

The DAG configuration limits active runs to one:

```python
max_active_runs=1
```

The manual execution began after the scheduled execution completed. This behavior was consistent with the configured concurrency restriction.

No scheduler restart or configuration change was required.

## 8. Ingestion and Data Quality Verification

The manual execution recorded:

| Metric | Result |
|---|---:|
| Google Sheets rows validated | 4,379 |
| S3 files uploaded | 0 |
| S3 files skipped | 62 |
| S3 records validated | 157,563 |
| Snowflake files discovered | 72 |
| Successful dbt model builds | 32 |
| Successful dbt data tests | 132 |
| Total successful dbt operations | 164 |

## 9. Independent Warehouse Reconciliation

The Snowflake file-load manifest contained:

| Metric | Result |
|---|---:|
| Manifest entries | 72 |
| Distinct source object keys | 72 |
| Expected rows | 235,793 |
| Loaded rows | 235,793 |
| Difference | 0 |

Actual raw table counts were independently compared against the manifest.

| Entity | Actual rows | Manifest rows | Difference |
|---|---:|---:|---:|
| APP_EVENTS | 77,490 | 77,490 | 0 |
| COMMISSION_CONTRACTS | 240 | 240 | 0 |
| COURIERS | 150 | 150 | 0 |
| COURIER_SHIFTS | 3,472 | 3,472 | 0 |
| DRIVER_GPS_PINGS | 80,073 | 80,073 | 0 |
| MARKETING | 5 | 5 | 0 |
| ORDERS | 15,500 | 15,500 | 0 |
| ORDER_ITEMS | 38,754 | 38,754 | 0 |
| PAYMENTS | 17,327 | 17,327 | 0 |
| REFUNDS | 662 | 662 | 0 |
| RESTAURANTS | 120 | 120 | 0 |
| USERS | 2,000 | 2,000 | 0 |
| **Total** | **235,793** | **235,793** | **0** |

All 12 source entities passed count-level reconciliation.

## 10. Limitations and Operational Considerations

- Deployment was performed locally using a cloud-registry-published image, not on a managed cloud Airflow service.
- Image publication is automated through GitHub Actions; application deployment was performed manually.
- The tested image was built from the identified historical commit, not the subsequent documentation or deployment configuration commits.
- Existing initialization and permissions services were reused. A fresh-environment deployment using only the published image was not tested.
- Repeat execution demonstrated stable record counts for unchanged source data.
- Live changed-record ingestion and new-file loading using the published image were not independently exercised during this integration test.
- Count-level reconciliation does not establish complete row-level equivalence.
- The image selection environment variable is scoped to the current PowerShell session and must be configured again in a new session when required.
- Runtime credentials and private keys remain external to the application image and must not be committed to Git.

## 11. Conclusion

The integration test demonstrated that the automated CI/CD workflow produces a deployable Docker image capable of successfully executing the CDEBite data engineering pipeline.

Both scheduled and manual executions succeeded, all dbt operations passed, and all 235,793 raw records reconciled against the Snowflake loading manifest.

This provides end-to-end verification of the application delivery process from version-controlled source code through automated image publication, application deployment, data ingestion, warehouse loading and analytical transformation.

## 12. Related Documentation

- [Airflow Orchestration](airflow_orchestration.md)
- [Continuous Integration and Delivery](ci_cd.md)
- [Data Notes](data_notes.md)