# CDEBite — End-to-End Data Engineering Platform

**CDE Bootcamp · Cohort 3 Capstone | Jude Nwagu · Group 25 | December 2026**

![Python](https://img.shields.io/badge/Python-3.13-3776AB?logo=python&logoColor=white) ![Snowflake](https://img.shields.io/badge/Snowflake-Warehouse-29B5E8?logo=snowflake&logoColor=white) ![dbt](https://img.shields.io/badge/dbt-1.12-FF694B?logo=dbt&logoColor=white) ![Airflow](https://img.shields.io/badge/Airflow-3.3.2-017CEE?logo=apacheairflow&logoColor=white) ![Terraform](https://img.shields.io/badge/Terraform-IaC-844FBA?logo=terraform&logoColor=white)

## 1. Project overview

CDEBite is a food delivery platform operating in Lisbon, Porto, Braga and Coimbra, Portugal. This capstone integrates transactional, application, logistics and supplementary business data into a central analytical warehouse for financial, operational and marketing decision-making.

The platform implements source-specific Python ingestion, persistent Parquet storage on AWS S3, Snowflake loading, dbt dimensional modelling, Airflow orchestration, Docker packaging, GitHub Actions CI/CD and Terraform-managed infrastructure.

## 2. Architecture

![CDEBite architecture](docs/architecture.png)

Python extracts records from three source systems and persists source-aligned Parquet files with ingestion metadata. A separate Python loader transfers these files from S3 to a Snowflake internal stage and executes COPY INTO. dbt builds cleaned, integrated and dimensional datasets; Snowflake Snowsight provides SQL analytics. Airflow coordinates the pipeline. Terraform provisions managed infrastructure, while GitHub Actions publishes validated application images to Docker Hub.

See [architecture documentation](docs/architecture.md) and [editable Draw.io source](docs/architecture.drawio).

## 3. Sources and verified scale

| Source | Entities | Raw files | Raw records |
| --- | --- | ---: | ---: |
| Supabase PostgreSQL | Users, restaurants, couriers, orders, order items, payments | 6 | 73,851 |
| AWS S3 | Application events, driver GPS pings | 62 | 157,563 |
| Google Sheets | Refunds, commission contracts, marketing, courier shifts | 4 | 4,379 |
| **Total** | **12 entities** | **72** | **235,793** |

The initial raw dataset occupies approximately 19.7 MiB. PostgreSQL credentials are retrieved from AWS Systems Manager Parameter Store. S3 source partitions are preserved. Four private spreadsheet copies are accessed through the Google Sheets API using a dedicated read-only service account.

The figures throughout this README describe the verified project dataset and implementation as of 22 December 2026, not a live dashboard. See [source data notes](docs/data_notes.md).

## 4. Technology stack

| Layer | Technology |
| --- | --- |
| Extraction and loading | Python 3.13, Psycopg, Boto3, Google Sheets API, Snowflake Connector |
| Raw storage | AWS S3, PyArrow, Parquet |
| Warehouse | Snowflake |
| Transformation | dbt Core 1.12.8, dbt Snowflake 1.12.6 |
| Orchestration | Apache Airflow 3.3.2, LocalExecutor, PostgreSQL metadata database |
| Packaging and delivery | Docker, Docker Compose, Docker Hub, GitHub Actions |
| Infrastructure | Terraform, AWS S3 remote state |
| Quality | uv, Ruff, unittest, dbt tests |
| Reporting | Snowflake Snowsight SQL, Microsoft Power BI Desktop |

Dependencies are declared in `pyproject.toml` and resolved through `uv.lock`.

## 5. Repository structure

```text
.github/workflows/       CI and image publication workflows
dags/                    Pipeline and notification diagnostic DAGs
dbt_project/             Models, macros, tests and profile template
docs/                    Architecture, operating evidence and business analysis
exploration/             Source profiling scripts
extraction/              Ingestion, checkpoints and warehouse loading
terraform/bootstrap/     Terraform state bucket
terraform/platform/      AWS raw data infrastructure
terraform/snowflake/     Warehouse infrastructure and access controls
tests/                   Python unit tests
.env.example             Non-secret configuration template
Dockerfile               Application image
docker-compose.yaml      Airflow runtime
docker-compose.runtime.yaml  Runtime credential configuration
pyproject.toml           Python dependencies and lint settings
uv.lock                  Dependency lock file
```

## 6. Infrastructure and security

Terraform manages the destination S3 bucket, state bucket, Snowflake warehouse, database, schemas, internal stage, Parquet format, roles, service identities and privileges. Platform and Snowflake state use encrypted S3 remote storage with locking. The bootstrap configuration uses local state to create the state bucket. S3 buckets have encryption, versioning, public access restrictions and destruction protection. Snowflake compute uses an X-Small warehouse with automatic suspension and resumption.

The assigned AWS permissions allow S3 and SSM access but do not allow the IAM role provisioning needed for a conventional Snowflake storage integration. Python-mediated internal-stage loading avoids this dependency. Existing source infrastructure and AWS identities are externally managed.

Dedicated Snowflake ingestion and transformation identities use key-pair authentication. The analyst role has read-only MARTS access; access to RAW, STAGING, INTERMEDIATE and CONTROL was denied in role verification. Secrets and private keys are excluded from Git and injected at runtime. Google Sheets access is read-only. Selected personal and precise location fields are omitted from analytical marts; this is not full anonymisation.

## 7. Incremental ingestion and warehouse loading

Raw records carry `_ingested_at`, `_source_system`, `_source_entity`, `_batch_id` and `_source_file` metadata. Explicit Arrow schemas preserve source types. Business cleaning is performed downstream.

| Source | Incremental strategy |
| --- | --- |
| Users, restaurants, orders, payments | Updated-at watermark with 24-hour overlap and change detection |
| Couriers, order items | Full snapshot comparison, persisting new or changed records |
| S3 events and GPS | Content hashes and version-specific object paths |
| Google Sheets | Content hashes of evaluated spreadsheet snapshots |

PostgreSQL checkpoints persist in S3. Deterministic batch identities, conditional writes and recovery logic support retry-safe ingestion. Checkpoints advance after validated persistence. Previously ingested S3 and spreadsheet versions are validated and skipped.

The warehouse loader validates Parquet schemas and row counts, computes checksums, uploads new files to an internal stage and executes COPY INTO. Successful COPY and manifest recording are transactional. `CONTROL.FILE_LOAD_MANIFEST` tracks object identity, checksum, target table, expected and loaded rows, query ID and load timestamp. Previously committed files are skipped.

Independent reconciliation confirmed 72 file identities and 235,793 records across all 12 raw tables. Unchanged-data reruns produced no duplicate file loads. Simulated PostgreSQL changed-record and interrupted-checkpoint recovery tests passed; live changed-record recovery and concurrent loading remain unverified.

## 8. dbt dimensional modelling

| Schema | Purpose | Models |
| --- | --- | ---: |
| RAW | Source-aligned warehouse tables | 12 raw tables (not dbt models) |
| STAGING | Cleaning, normalisation and deduplication | 12 views |
| INTERMEDIATE | Business integration and enrichment | 5 views |
| MARTS | Dimensions, facts and reporting | 15 tables |
| CONTROL | File loading metadata | Operational manifest |

Staging selects latest records, normalises identifiers and promotion codes, parses event JSON and converts spreadsheet dates. GPS deduplication retains 79,241 unique pings from 80,073 raw records. Intermediate models aggregate payments, refunds and items before order-level joins and match effective commission contracts.

**Dimensions:** `dim_users`, `dim_restaurants`, `dim_couriers`, `dim_campaigns`, `dim_date`. Dimensions use natural keys and current-state attributes.

| Fact | Grain | Verified rows |
| --- | --- | ---: |
| fct_orders | Order | 15,500 |
| fct_order_items | Order item | 38,754 |
| fct_payments | Payment attempt | 17,327 |
| fct_refunds | Refund record | 662 |
| fct_courier_shifts | Courier shift | 3,472 |
| fct_app_events | Application event | 77,490 |
| fct_driver_gps_pings | Deduplicated GPS ping | 79,241 |

| Reporting mart | Grain | Rows |
| --- | --- | ---: |
| mart_finance_daily | Reporting date | 31 |
| mart_operations_daily_city | Date and restaurant city | 124 |
| mart_marketing_campaign_performance | Campaign | 5 |

The full dbt build verified **32 models and 132 tests**, including four custom reconciliation tests: `PASS=164 WARN=0 ERROR=0 SKIP=0`.

## 9. Airflow orchestration

```mermaid
flowchart LR
    PG[PostgreSQL incremental] --> LOAD[Snowflake load]
    S3[S3 ingestion] --> LOAD
    GS[Google Sheets ingestion] --> LOAD
    LOAD --> DBT[dbt build]
```

The `cdebite_data_pipeline` DAG runs daily at 02:00 UTC (03:00 WAT), with catchup disabled, one active run and at most two active tasks. All three ingestion tasks must succeed before warehouse loading; dbt follows successful loading. Tasks have two retries, exponential backoff starting at five minutes, a maximum retry delay of 20 minutes and a 60-minute execution timeout.

SMTP delivery and final failure notifications were verified through diagnostic DAGs. A controlled failure produced three attempts and a final alert. Scheduled and manual main-pipeline executions succeeded, including executions using a registry-published image. The local Docker environment must remain running for scheduled execution.

See [Airflow orchestration](docs/airflow_orchestration.md).

## 10. Docker and CI/CD

The custom Airflow image packages extraction code, DAGs, dbt models, tests and locked dependencies. Docker Compose runs the API server, scheduler, DAG processor and PostgreSQL metadata service. LocalExecutor runs pipeline tasks. Credentials are supplied separately through environment configuration and read-only mounts.

CI validates the lock file, installs dependencies, runs Ruff, compilation checks, 11 Python unit tests and dependency compatibility checks. It runs on pull requests, main-branch pushes and manual dispatch.

CD builds and verifies the exact successfully validated main-branch commit, publishes a commit-SHA tag to the private Docker Hub repository `judoski366/cdebite-airflow`, and updates `latest` when the commit remains current. A published image was pulled, digest and revision verified, and deployed to the local runtime while preserving the metadata database.

Image publication is automated; runtime deployment is manual. See [CI/CD implementation](docs/ci_cd.md) and [registry deployment](docs/registry_deployment.md).

## 11. Setup and operation

### Prerequisites and configuration

Use Git, Python 3.13, uv, AWS CLI, Terraform, Docker and Docker Compose. Authorised access to the original sources, private GitHub repository, Snowflake and (for registry deployment) Docker Hub is required. This repository does not grant access to the underlying datasets.

From the repository root in PowerShell:

```powershell
git clone https://github.com/JudeNwagu/cdebite-data-platform.git
cd cdebite-data-platform
uv sync --locked --dev
.\.venv\Scripts\Activate.ps1
```

For a **new local configuration only**, copy `.env.example` to `.env` and `dbt_project/profiles.example.yml` to `dbt_project/profiles.yml`. Populate the required AWS, spreadsheet and Snowflake settings using authorised credentials. Do not overwrite existing working configuration. Keep private keys outside the repository.

### Infrastructure and initial load

For a new environment, review and adapt Terraform account identifiers, bucket names, backend configuration and service public keys. Provision in order: `terraform/bootstrap`, `terraform/platform`, `terraform/snowflake`. In each directory run `terraform init`, `terraform validate` and `terraform plan`; apply only after reviewing the plan. Existing deployments must use their existing state. Do not recreate or destroy infrastructure blindly.

After configuring source access, inspect the initial PostgreSQL ingestion and checkpoint utility arguments:

```powershell
python -m extraction.ingest_postgres --help
python -m extraction.initialize_checkpoints --help
```

Run initial PostgreSQL ingestion with `--all`, a unique `--batch-id` and the actual UTC `--ingested-at` timestamp. Initialise checkpoints against the validated initial batch before enabling incremental ingestion. Do not reset existing checkpoints.

```powershell
python -m extraction.ingest_s3 --all
python -m extraction.ingest_google_sheets --all
python -m extraction.initialize_warehouse
python -m extraction.load_all_snowflake --all --dry-run
python -m extraction.load_all_snowflake --all
```

These operations require the appropriate configured ingestion identity. The initial-load and provisioning steps are not intended to be repeated on the existing deployment.

### Transformation and incremental processing

The local dbt wrapper prompts for the transformation key passphrase and uses the original Windows credential layout. Adapt paths for a different environment.

```powershell
python dbt_project/run_dbt.py debug
python dbt_project/run_dbt.py build
python dbt_project/run_dbt.py docs generate
python -m extraction.ingest_postgres_incremental --all
```

The final command previews incremental changes. Add `--apply` only when ready to persist changes.

### Airflow runtime

Prepare `.env.airflow` (database password, JWT, API and Fernet secrets) and `.env.runtime` (Snowflake passphrases), in addition to `.env`. Review the credential mount paths in `docker-compose.runtime.yaml`. See the [Airflow operating guide](docs/airflow_orchestration.md) for details.

For a local image deployment, build the default image:

```powershell
docker build -t cdebite-airflow:0.2.0 .
docker compose --env-file .env.airflow -f docker-compose.yaml -f docker-compose.runtime.yaml config --quiet
docker compose --env-file .env.airflow -f docker-compose.yaml -f docker-compose.runtime.yaml up -d
docker compose --env-file .env.airflow -f docker-compose.yaml -f docker-compose.runtime.yaml ps
```

For a registry image, follow [registry deployment](docs/registry_deployment.md) and set `CDEBITE_AIRFLOW_IMAGE` to the verified image reference. Open `http://localhost:8080`, configure the `email_con` SMTP connection, and trigger the main DAG manually or unpause it for scheduled execution.

### Local quality checks

```powershell
uv lock --check
uv run --locked ruff check extraction dags tests dbt_project
uv run --locked python -m compileall -q extraction dags tests dbt_project
uv run --locked python -m unittest discover -s tests -v
uv pip check
```

## 12. Verification evidence

| Check | Observed result |
| --- | --- |
| Initial raw ingestion and warehouse reconciliation | 235,793 records, 72 files, 12 entities |
| Unchanged-data reruns | No duplicate file loading |
| Python unit tests | 11 passed |
| dbt build | 164 passed; no warnings, errors or skips |
| Scheduled and manual Airflow runs | Successful |
| Controlled failure | Two retries and final email verified |
| CI and registry publication | Successful |
| Registry-based runtime execution | Successful |
| Analyst access | MARTS access verified; other schemas denied |
| Terraform post-apply plans | No changes observed |

These are observed project results, not guarantees of production-scale reliability.

## 13. Business insights and recommendations

October 2026 analysis produced the following results:

| Metric | Result |
| --- | ---: |
| Orders | 15,500 |
| Delivered orders | 12,402 (80.01%) |
| Cancelled orders | 1,098 (7.08%) |
| Incomplete orders | 2,000 |
| Successful payments | €1,104,276.18 |
| Approved refunds | €13,592.46 |
| Successful payments less approved refunds | €1,090,683.72 |
| Delivered order value | €947,295.75 |
| Estimated platform revenue (commissions and delivery fees) | €228,025.26 |
| Estimated base courier costs | €291,888.00 |
| Estimated revenue less base courier costs | −€63,862.74 |

The estimated revenue-cost gap is not net profit or a confirmed accounting loss. Payments are analysed by order cohort rather than cash-flow date.

| City | Completion rate | Average delivery time |
| --- | ---: | ---: |
| Lisbon | 80.60% | 46.66 min |
| Porto | 79.55% | 48.76 min |
| Braga | 79.79% | 48.06 min |
| Coimbra | 80.08% | 48.22 min |

Porto had the highest average delivery time; Braga had the highest cancellation rate. Of 4,283 promotional orders, 1,965 (45.88%) had at least one eligibility flag, including minimum-order or restaurant-city mismatch. These are investigation flags, not confirmed violations. Restaurant city is a proxy, and the analysis does not establish causal campaign ROI.

**Management priorities:** review courier scheduling and unit economics; investigate Porto delays and Braga cancellations; validate promotion eligibility; investigate incomplete orders and pending refunds; assess Lisbon as an internal benchmark.

See [business insights](docs/business_insights.md) and [reproducible analytical SQL](docs/business_analysis.sql).

### Power BI Management Reporting

The platform includes a three-page Power BI Desktop report connected to the curated Snowflake business marts using Import mode and RSA key-pair authentication.

#### Executive and Financial Performance

![Executive and Financial Performance](docs/powerbi/executive_finance.png)

#### Operational Performance

![Operational Performance](docs/powerbi/operations.png)

#### Marketing and Campaign Performance

![Marketing and Campaign Performance](docs/powerbi/marketing.png)

The report supports management analysis through KPI cards, comparative charts, trend analysis and report-specific slicers.

See the [Power BI integration documentation](docs/powerbi_integration.md) for connection configuration, security, reporting architecture, verification status and limitations.


## 14. Design decisions and future enhancements

| Design decision | Rationale and next steps |
| --- | --- |
| Local Airflow with LocalExecutor | Appropriate for the current workload and available machine resources. Scheduled runs require the local Docker runtime to remain available; cloud-hosted orchestration is a future enhancement. |
| Automated image delivery with controlled manual deployment | CI/CD validates and publishes versioned images. Automated runtime rollout and rollback are future enhancements. |
| Incremental ingestion and recovery | Watermarks, snapshot comparison and checkpoints support repeatable ingestion. Hard deletes are not propagated; live changed-record recovery, concurrent ingestion/loading and transaction failure scenarios require further testing. |
| Content-based snapshot versioning | Identical content is not re-ingested. A source reverting to an earlier version is not fully represented as a new chronological snapshot. |
| Current-state dimensions | Natural business keys and current attributes support the reporting models. Historical Type 2 tracking can be added when required. |
| Timestamp handling | UTC is used where applicable; the authoritative business reporting timezone requires confirmation. |
| Runtime credential injection | Secrets remain outside application images. Production-grade secret management and task-level credential isolation are future enhancements. |

Further opportunities include monitoring, data freshness checks, Power BI Service publication, scheduled BI refresh and business validation of financial estimates and promotional eligibility flags.

The implemented reporting interfaces are Snowflake Snowsight SQL and Microsoft Power BI Desktop. Power BI connects to the curated Snowflake business marts using a dedicated read-only service identity and RSA key-pair authentication.

## 15. Supporting documentation

| Document | Contents |
| --- | --- |
| [Architecture](docs/architecture.md) | Detailed design, data flow and infrastructure |
| [Source notes](docs/data_notes.md) | Profiling and source considerations |
| [Airflow orchestration](docs/airflow_orchestration.md) | Configuration, execution and failure evidence |
| [CI/CD](docs/ci_cd.md) | Automated quality checks and image delivery |
| [Registry deployment](docs/registry_deployment.md) | Image verification and runtime deployment |
| [Business analysis SQL](docs/business_analysis.sql) | Analytical queries |
| [Business insights](docs/business_insights.md) | Findings, assumptions and recommendations |
| [Management presentation](docs/CDEBite_Management_Presentation.pptx) | Project overview, verified implementation evidence, business insights and management recommendations |

## Conclusion

CDEBite demonstrates a working end-to-end analytical platform integrating heterogeneous sources, persistent raw storage, incremental ingestion, warehouse loading, dimensional modelling, orchestration and automated image delivery. Successful pipeline executions, reconciliation and automated tests support the implementation under the verified project conditions. The documented design decisions and future enhancements provide a clear path towards production readiness.
