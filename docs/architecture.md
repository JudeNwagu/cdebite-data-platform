
# CDEBite Data Platform Architecture

## 1. Architecture Overview

The CDEBite data platform integrates transactional,
application, logistics and supplementary business data
into a centralised analytical warehouse.

The architecture separates source extraction, raw storage,
warehouse loading, transformation, orchestration and
business reporting.

## 2. End-to-End Data Architecture

![CDEBite end-to-end architecture](architecture.png)

[Editable Draw.io diagram](architecture.drawio)

### Detailed data flow

```mermaid
flowchart TB
    subgraph SRC["1. Source Systems"]
        direction LR
        PG["Supabase PostgreSQL<br/>Users, Restaurants, Couriers<br/>Orders, Order Items, Payments"]
        S3SRC["AWS S3 Source Bucket<br/>Application Events<br/>Driver GPS Pings"]
        GS["Private Google Sheets<br/>Refunds, Commission Contracts<br/>Marketing, Courier Shifts"]
    end

    subgraph ING["2. Python Extraction and Ingestion"]
        direction LR
        PGE["PostgreSQL Extraction<br/>Watermarks and Snapshot Comparison"]
        S3E["S3 Extraction<br/>Source Content Hashing"]
        GSE["Google Sheets API<br/>Snapshot Hashing"]
    end

    PG --> PGE
    S3SRC --> S3E
    GS --> GSE

    subgraph LAKE["3. AWS S3 Raw Data Lake"]
        RAW["Raw Parquet Objects<br/>12 Source Entities<br/>Ingestion Metadata"]
        CP["PostgreSQL Checkpoints"]
    end

    PGE --> RAW
    S3E --> RAW
    GSE --> RAW
    PGE <--> CP

    LOAD["Python Warehouse Loader<br/>Schema and Checksum Validation"]

    subgraph SF["4. Snowflake Data Warehouse"]
        STAGE["Snowflake Internal Stage<br/>PUT and COPY INTO"]
        RAWDB["RAW Schema<br/>12 Raw Tables"]
        MANIFEST["CONTROL Schema<br/>File Load Manifest"]

        LOAD --> STAGE
        STAGE --> RAWDB
        LOAD <--> MANIFEST

        subgraph DBT["5. dbt Transformation"]
            STG["STAGING Schema<br/>12 Views<br/>Cleaning and Deduplication"]
            INT["INTERMEDIATE Schema<br/>5 Views<br/>Integration and Enrichment"]
            MART["MARTS Schema<br/>5 Dimensions and 7 Facts"]
            BIZ["Business Reporting Marts<br/>Finance, Operations, Marketing"]

            STG --> INT
            STG --> MART
            INT --> MART
            MART --> BIZ
        end

        RAWDB --> STG
    end

    RAW --> LOAD

    subgraph REPORT["6. Business Consumption"]
        ANALYST["Read-Only Analyst Role"]
        FIN["Financial Analysis"]
        OPS["Operational Analysis"]
        MKT["Marketing Analysis"]
        MGMT["Management Insights<br/>and Recommendations"]

        ANALYST --> FIN
        ANALYST --> OPS
        ANALYST --> MKT
        FIN --> MGMT
        OPS --> MGMT
        MKT --> MGMT
    end

    BIZ --> ANALYST

    classDef source fill:#E8F0FE,stroke:#2563EB,color:#172554
    classDef ingestion fill:#EDE9FE,stroke:#7C3AED,color:#2E1065
    classDef storage fill:#FEF3C7,stroke:#D97706,color:#451A03
    classDef warehouse fill:#E0F2FE,stroke:#0284C7,color:#082F49
    classDef transform fill:#DCFCE7,stroke:#16A34A,color:#14532D
    classDef reporting fill:#F1F5F9,stroke:#475569,color:#0F172A

    class PG,S3SRC,GS source
    class PGE,S3E,GSE ingestion
    class RAW,CP storage
    class LOAD,STAGE,RAWDB,MANIFEST warehouse
    class STG,INT,MART,BIZ transform
    class ANALYST,FIN,OPS,MKT,MGMT reporting
```

## 3. Pipeline Orchestration

Apache Airflow coordinates the ingestion, warehouse loading
and transformation tasks.

The three extraction tasks are independent. Warehouse
loading begins only after all three extraction tasks
complete successfully.

```mermaid
flowchart TB
    SCHEDULE["Daily Schedule<br/>02:00 UTC / 03:00 WAT"]
    MANUAL["Manual Trigger"]
    DAG["CDEBite Data Pipeline DAG"]

    SCHEDULE --> DAG
    MANUAL --> DAG

    DAG --> PG["PostgreSQL Incremental Ingestion"]
    DAG --> S3["S3 Source Ingestion"]
    DAG --> GS["Google Sheets Ingestion"]

    PG --> LOAD["Snowflake Warehouse Loading"]
    S3 --> LOAD
    GS --> LOAD

    LOAD --> DBT["dbt Build<br/>32 Models and 132 Tests"]
    DBT --> SUCCESS["Successful Pipeline Run"]

    PG -.-> FAILURE["Task Failure Handling"]
    S3 -.-> FAILURE
    GS -.-> FAILURE
    LOAD -.-> FAILURE
    DBT -.-> FAILURE

    FAILURE --> RETRY["Configured Retries<br/>Exponential Backoff"]
    RETRY -->|"Retry succeeds"| RESUME["Continue Pipeline"]
    RETRY -->|"Retries exhausted"| EXHAUSTED["Final Failure After Retries"]
    EXHAUSTED --> SMTP["SMTP Email Notification"]

    classDef task fill:#E0F2FE,stroke:#0284C7,color:#082F49
    classDef success fill:#DCFCE7,stroke:#16A34A,color:#14532D
    classDef failure fill:#FEE2E2,stroke:#DC2626,color:#7F1D1D

    class PG,S3,GS,LOAD,DBT task
    class SUCCESS success
    class FAILURE,RETRY,EXHAUSTED,SMTP failure
```

### Orchestration configuration

| Setting | Configuration |
| --- | --- |
| Airflow version | 3.3.2 |
| Executor | LocalExecutor |
| Metadata database | PostgreSQL |
| Deployment | Local Docker Compose |
| Schedule | Daily at 02:00 UTC |
| Catchup | Disabled |
| Maximum active DAG runs | 1 |
| Maximum active tasks | 2 |
| Task retries | 2 |
| Initial retry delay | 5 minutes |
| Retry strategy | Exponential backoff |
| Maximum retry delay | 20 minutes |
| Task execution timeout | 60 minutes |
| Failure notification | SMTP email |

The schedule is a project configuration decision rather
than a confirmed business scheduling requirement.

## 4. Infrastructure and CI/CD Architecture

```mermaid
flowchart TB
    DEV["Developer<br/>VS Code and Git"]
    REPO["Private GitHub Repository"]
    CI["GitHub Actions CI<br/>Ruff, Compilation, Unit Tests<br/>Dependency Validation"]
    CD["GitHub Actions CD<br/>Docker Build and Verification"]
    HUB["Private Docker Hub Registry<br/>Commit SHA and Latest Tags"]
    DEPLOY["Manual Registry Image Deployment"]

    DEV --> REPO
    REPO --> CI
    CI -->|"Successful main branch push"| CD
    CD --> HUB
    HUB --> DEPLOY

    subgraph RUNTIME["Local Docker Compose Runtime"]
        API["Airflow API Server"]
        SCHED["Airflow Scheduler<br/>LocalExecutor"]
        PROC["Airflow DAG Processor"]
        META["PostgreSQL Metadata Database"]
        TASKS["Pipeline Task Processes"]

        API <--> META
        SCHED <--> META
        PROC <--> META
        SCHED --> TASKS
        TASKS -->|"Execution API"| API
    end

    DEPLOY --> API
    DEPLOY --> SCHED
    DEPLOY --> PROC

    subgraph IAC["Terraform Infrastructure Management"]
        BOOT["Bootstrap Configuration"]
        PLATFORM["AWS Platform Configuration"]
        SFTF["Snowflake Configuration"]
    end

    STATE["AWS S3 Remote Terraform State"]
    AWS["AWS S3 Raw Data Infrastructure"]
    SF["Snowflake Warehouse, Database<br/>Schemas, Roles and Service Users"]

    BOOT --> STATE
    PLATFORM <--> STATE
    SFTF <--> STATE
    PLATFORM --> AWS
    SFTF --> SF

    SECRETS["Local Runtime Configuration<br/>Environment Variables and<br/>Read-Only Credential Mounts"]
    SSM["AWS Systems Manager<br/>Source Database Credentials"]

    SECRETS -.-> SCHED
    TASKS --> SSM
    TASKS --> AWS
    TASKS --> SF

    classDef cicd fill:#EDE9FE,stroke:#7C3AED,color:#2E1065
    classDef runtime fill:#E0F2FE,stroke:#0284C7,color:#082F49
    classDef infra fill:#FEF3C7,stroke:#D97706,color:#451A03
    classDef security fill:#F1F5F9,stroke:#475569,color:#0F172A

    class DEV,REPO,CI,CD,HUB,DEPLOY cicd
    class API,SCHED,PROC,META,TASKS runtime
    class BOOT,PLATFORM,SFTF,STATE,AWS,SF infra
    class SECRETS,SSM security
```

The CI/CD workflow automatically builds and publishes
the container image after successful main-branch CI.

Deployment of the published image into the local Airflow
environment is performed manually.

Terraform provisions the managed AWS and Snowflake
infrastructure independently of application image
publication.

## 5. Architecture Components

| Component | Responsibility |
| --- | --- |
| PostgreSQL | Transactional source data |
| Source AWS S3 | Application events and GPS datasets |
| Google Sheets | Supplementary business records |
| Python | Extraction, validation and warehouse loading |
| PyArrow and Parquet | Typed raw data storage |
| Destination AWS S3 | Persistent raw data lake |
| AWS Systems Manager | Retrieval of source database credentials |
| Snowflake | Central analytical data warehouse |
| dbt | Transformation, modelling and data testing |
| Apache Airflow | Pipeline scheduling and orchestration |
| PostgreSQL metadata database | Airflow operational metadata |
| Docker Compose | Local container runtime |
| Docker Hub | Container image registry |
| GitHub Actions | Continuous integration and image delivery |
| Terraform | Infrastructure provisioning and state management |
| Snowflake Snowsight | Business analysis and reporting |

## 6. Data Processing and Idempotency

### PostgreSQL

Incremental extraction uses updated-at watermarks with
an overlap window for supported tables.

Tables without suitable update timestamps use snapshot
comparison.

Persistent S3 checkpoints record committed ingestion
progress. Deterministic batch identities and recovery
logic support retry-safe processing.

### S3 source datasets

Source file content hashes identify previously processed
file versions.

Source partition information is preserved in destination
object paths.

Previously ingested versions are validated and skipped.

### Google Sheets

The Google Sheets API retrieves evaluated spreadsheet
values using a dedicated read-only service account.

Content hashes identify previously ingested snapshots.

### Snowflake loading

Python downloads raw Parquet objects from S3 and uploads
them to a Snowflake internal stage.

COPY INTO loads the files into the corresponding raw tables.

A persistent file load manifest records object identities,
checksums, expected row counts and loaded row counts.

Previously committed files are skipped.

### dbt transformation

Staging models standardise and deduplicate source records.

Intermediate models integrate business entities and
prepare enriched analytical datasets.

Dimensional models and business marts provide reusable
reporting structures.

## 7. Security Architecture

The platform applies the following security controls:

- S3 server-side encryption, versioning and public access
  restrictions.
- Terraform-managed Snowflake roles and service identities.
- Encrypted private keys for Snowflake service authentication.
- Read-only Google Sheets service account access.
- AWS Systems Manager retrieval of source database credentials.
- Read-only analyst access to the MARTS schema.
- Private GitHub and Docker Hub repositories.
- Git and Docker build exclusions for sensitive files.
- Runtime credential injection rather than embedding secrets
  in container images.

Snowflake ingestion and transformation responsibilities
are separated through dedicated roles and service users.

A dedicated BI service identity was provisioned, but Power BI
authentication was not successfully completed. Power BI is
not part of the implemented reporting architecture.

## 8. Verified Implementation Scale

The following figures describe the verified October 2026
dataset and deployed platform as of 22 December 2026.

| Metric | Verified result |
| --- | ---: |
| Source systems | 3 |
| Source entities | 12 |
| Raw Parquet objects | 72 |
| Raw records | 235,793 |
| Snowflake raw tables | 12 |
| dbt staging views | 12 |
| dbt intermediate views | 5 |
| Dimension tables | 5 |
| Fact tables | 7 |
| Business reporting marts | 3 |
| Total dbt models | 32 |
| dbt data tests | 132 |
| Python unit tests | 11 |
| Main pipeline tasks | 5 |

Scheduled and manual end-to-end pipeline runs completed
successfully, including runs using a registry-published
Docker image.

Repeated ingestion and warehouse loading runs reconciled
the same 235,793 raw records without duplicate file loading.

## 9. Design Decisions and Limitations

### Snowflake internal stage

The assigned AWS account provides S3 and SSM permissions
but does not permit the required IAM role provisioning
for a conventional Snowflake storage integration.

The platform therefore uses Python-mediated transfer
from AWS S3 to a Snowflake internal stage.

### Local Airflow deployment

LocalExecutor was selected for the available development
machine resources and project data volume.

The runtime is not an always-on managed cloud service.
Scheduled execution requires the local Docker environment
to be running.

### Incremental processing

The platform implements incremental and idempotent
processing with checkpoint and file-manifest controls.

Live unchanged-data reruns and simulated PostgreSQL
changed-record recovery were verified.

Live changed-record recovery, hard-delete propagation
and concurrent ingestion remain limitations.

### Snapshot versioning

Content hashing prevents repeated ingestion of identical
source versions.

Source content reverting to a previously ingested version
is not fully handled as a new chronological snapshot.

### Dimensional modelling

The dimensional models use natural business keys and
current-state attributes.

Full historical dimension tracking is not implemented.

### Reporting

Snowflake SQL and Microsoft Power BI Desktop are the implemented reporting interfaces. Power BI consumes three curated Snowflake business marts through a dedicated read-only analyst service identity using RSA key-pair authentication and Import mode. The report provides executive, operational and marketing analytics.

Financial estimates and promotional eligibility findings
require business validation before being treated as
confirmed accounting or operational outcomes.

## 10. Supporting Documentation

- [Airflow orchestration](airflow_orchestration.md)
- [CI/CD implementation](ci_cd.md)
- [Registry deployment](registry_deployment.md)
- [Business analytical queries](business_analysis.sql)
- [Business insights](business_insights.md)
- [Source data notes](data_notes.md)
