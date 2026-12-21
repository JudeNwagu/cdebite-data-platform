"""Read private Google Sheets using service account authentication."""

import os

from google.oauth2 import service_account
from googleapiclient.discovery import build

from extraction.config import (
    GOOGLE_SHEETS_CONFIG,
    GOOGLE_SHEETS_SCOPE,
)
from extraction.schemas import GOOGLE_SHEETS_SCHEMAS


def get_sheets_service():
    """Create an authenticated, read-only Google Sheets client."""

    credential_path = os.environ["GOOGLE_APPLICATION_CREDENTIALS"]

    credentials = (
        service_account.Credentials.from_service_account_file(
            credential_path,
            scopes=[GOOGLE_SHEETS_SCOPE],
        )
    )

    return build(
        "sheets",
        "v4",
        credentials=credentials,
        cache_discovery=False,
    )


def extract_google_sheet(entity: str) -> dict:
    """Extract and validate evaluated spreadsheet cell values."""

    if entity not in GOOGLE_SHEETS_CONFIG:
        raise ValueError(f"Unsupported spreadsheet: {entity}")

    config = GOOGLE_SHEETS_CONFIG[entity]

    spreadsheet_id = os.getenv(config["id_env"], "").strip()

    if not spreadsheet_id or spreadsheet_id.startswith("PASTE_"):
        raise ValueError(
            f"Missing or invalid spreadsheet ID for {entity}. "
            f"Configure {config['id_env']}."
        )

    service = get_sheets_service()

    try:
        metadata = service.spreadsheets().get(
            spreadsheetId=spreadsheet_id,
            fields="properties(title,locale,timeZone)",
        ).execute()

        properties = metadata["properties"]

        if properties["title"] != config["title"]:
            raise RuntimeError(
                f"Spreadsheet identity mismatch for {entity}"
            )

        tab = config["tab"].replace("'", "''")

        response = service.spreadsheets().values().get(
            spreadsheetId=spreadsheet_id,
            range=f"'{tab}'",
            majorDimension="ROWS",
            valueRenderOption="UNFORMATTED_VALUE",
            dateTimeRenderOption="SERIAL_NUMBER",
        ).execute()

    finally:
        service.close()

    values = response.get("values", [])

    if not values:
        raise RuntimeError(f"Empty spreadsheet: {entity}")

    headers = values[0]

    expected_headers = GOOGLE_SHEETS_SCHEMAS[entity].names

    if headers != expected_headers:
        raise RuntimeError(
            f"Unexpected column definitions for {entity}"
        )

    records = []

    for row in values[1:]:

        if len(row) > len(headers):
            raise RuntimeError("Data row exceeds header width.")

        padded = row + [None] * (len(headers) - len(row))

        if all(value is None or value == "" for value in padded):
            continue

        record = dict(zip(headers, padded, strict=True))
        records.append(record)

    if not records:
        raise RuntimeError(f"No populated records for {entity}")

    return {
        "entity": entity,
        "spreadsheet_id": spreadsheet_id,
        "spreadsheet_title": properties["title"],
        "locale": properties.get("locale"),
        "timezone": properties.get("timeZone"),
        "tab": config["tab"],
        "headers": headers,
        "records": records,
    }
