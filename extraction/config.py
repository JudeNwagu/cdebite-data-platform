"""Central configuration for CDEBite data ingestion."""

import os
from pathlib import Path

from dotenv import load_dotenv


# Load persistent local configuration
PROJECT_ROOT = Path(__file__).resolve().parent.parent

load_dotenv(
    dotenv_path=PROJECT_ROOT / ".env",
    override=False,
)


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


# Google Sheets source configuration
GOOGLE_SHEETS_SCOPE = (
    "https://www.googleapis.com/auth/spreadsheets.readonly"
)

GOOGLE_SHEETS_CONFIG = {
    "refunds": {
        "id_env": "REFUNDS_SPREADSHEET_ID",
        "title": "Copy of support_refunds_disputes",
        "tab": "Sheet1",
    },
    "commission_contracts": {
        "id_env": "COMMISSION_SPREADSHEET_ID",
        "title": "Copy of restuarant_commission_contracts",
        "tab": "Sheet1",
    },
    "marketing": {
        "id_env": "MARKETING_SPREADSHEET_ID",
        "title": "Copy of marketing_campaigns_promos",
        "tab": "Sheet1",
    },
    "courier_shifts": {
        "id_env": "COURIER_SHIFTS_SPREADSHEET_ID",
        "title": "Copy of courier_shifts_incentives",
        "tab": "Sheet1",
    },
}