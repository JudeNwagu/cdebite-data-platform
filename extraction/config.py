"""Central configuration for CDEBite data ingestion."""

import os


# AWS configuration
AWS_REGION = os.getenv("AWS_REGION", "eu-central-1")

# PostgreSQL source configuration
POSTGRES_SSM_PARAMETER = os.getenv(
    "POSTGRES_SSM_PARAMETER",
    "/production/supabase/database/credentials",
)

POSTGRES_SCHEMA = "cde_capstone_project"

POSTGRES_PORT = int(os.getenv("POSTGRES_PORT", "5432"))

POSTGRES_CONNECT_TIMEOUT = 15

# Destination raw-data lake
RAW_DATA_BUCKET = os.getenv(
    "RAW_DATA_BUCKET",
    "cdebite-raw-data-340752803932-eu-central-1",
)
# Organiser-provided S3 source
SOURCE_DATA_BUCKET = os.getenv(
    "SOURCE_DATA_BUCKET",
    "cde-capstone-project",
)

SOURCE_DATA_PREFIX = "cdebite/"