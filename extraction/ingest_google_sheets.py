"""Content-based Google Sheets snapshot ingestion into S3."""

import argparse
import hashlib
import json
import logging
from datetime import UTC, datetime

import pyarrow as pa
from botocore.exceptions import ClientError

from extraction.config import RAW_DATA_BUCKET
from extraction.google_sheets import extract_google_sheet
from extraction.parquet_utils import (
    read_parquet_bytes,
    table_to_parquet_bytes,
)
from extraction.s3_utils import (
    download_object_bytes,
    get_object_metadata,
    upload_parquet_bytes,
)
from extraction.schemas import (
    GOOGLE_SHEETS_BUSINESS_KEYS,
    GOOGLE_SHEETS_SCHEMAS,
    INGESTION_METADATA_FIELDS,
)

logger = logging.getLogger(__name__)


def build_sheet_table(snapshot: dict) -> pa.Table:
    """Convert spreadsheet records using the explicit source schema."""

    entity = snapshot["entity"]
    schema = GOOGLE_SHEETS_SCHEMAS[entity]

    prepared_records = []

    for record in snapshot["records"]:

        prepared = {}

        for field in schema:

            value = record[field.name]

            if value is None or value == "":
                prepared[field.name] = None
                continue

            if pa.types.is_string(field.type):

                if not isinstance(value, str):
                    raise TypeError(
                        f"Expected text in {field.name}"
                    )

            elif pa.types.is_integer(field.type):

                if type(value) is not int:
                    raise TypeError(
                        f"Expected integer in {field.name}"
                    )

            elif (
                pa.types.is_floating(field.type)
                and type(value) not in (int, float)
            ):
                raise TypeError(
                    f"Expected numeric value in {field.name}"
                )

            prepared[field.name] = value

        prepared_records.append(prepared)

    table = pa.Table.from_pylist(
        prepared_records,
        schema=schema,
    )

    table.validate(full=True)

    return table


def get_snapshot_hash(snapshot: dict) -> str:
    """Calculate a deterministic fingerprint of the source snapshot."""

    payload = {
        "entity": snapshot["entity"],
        "spreadsheet_id": snapshot["spreadsheet_id"],
        "tab": snapshot["tab"],
        "headers": snapshot["headers"],
        "records": snapshot["records"],
        "timezone": snapshot["timezone"],
        "locale": snapshot["locale"],
    }

    data = json.dumps(
        payload,
        sort_keys=True,
        ensure_ascii=False,
        separators=(",", ":"),
        allow_nan=False,
    ).encode("utf-8")

    return hashlib.sha256(data).hexdigest()


def destination_exists(object_key: str) -> bool:
    """Check whether a snapshot has already been stored."""

    try:
        get_object_metadata(object_key)
        return True

    except ClientError as error:

        status = error.response.get(
            "ResponseMetadata", {}
        ).get("HTTPStatusCode")

        if status == 404:
            return False

        raise


def append_sheet_metadata(
    table: pa.Table,
    entity: str,
    source_uri: str,
    batch_id: str,
    ingested_at: datetime,
) -> pa.Table:
    """Append the standard ingestion metadata fields."""

    values = {
        "_ingested_at": ingested_at,
        "_source_system": "google_sheets",
        "_source_entity": entity,
        "_batch_id": batch_id,
        "_source_file": source_uri,
    }

    for field in INGESTION_METADATA_FIELDS:

        column = pa.array(
            [values[field.name]] * table.num_rows,
            type=field.type,
        )

        table = table.append_column(field, column)

    table.validate(full=True)

    return table


def ingest_google_sheet(entity: str) -> dict:
    """Ingest one spreadsheet snapshot and verify persisted data."""

    logger.info("Extracting spreadsheet: %s", entity)

    snapshot = extract_google_sheet(entity)

    source_table = build_sheet_table(snapshot)

    snapshot_hash = get_snapshot_hash(snapshot)
    batch_id = f"sheets-{snapshot_hash}"

    source_uri = (
        "https://docs.google.com/spreadsheets/d/"
        f"{snapshot['spreadsheet_id']}/"
        f"edit#sheet={snapshot['tab']}"
    )

    object_key = (
        f"raw/google_sheets/{entity}/"
        f"source_version={snapshot_hash}/"
        f"{entity}.parquet"
    )

    business_key = GOOGLE_SHEETS_BUSINESS_KEYS[entity]

    identifiers = source_table[business_key].to_pylist()

    non_null_ids = [
        value for value in identifiers
        if value is not None
    ]

    null_ids = len(identifiers) - len(non_null_ids)
    duplicate_ids = len(non_null_ids) - len(set(non_null_ids))

    if null_ids or duplicate_ids:
        logger.warning(
            "%s | null_keys=%s | duplicate_keys=%s",
            entity,
            null_ids,
            duplicate_ids,
        )

    if destination_exists(object_key):

        status = "SKIPPED"

    else:

        raw_table = append_sheet_metadata(
            table=source_table,
            entity=entity,
            source_uri=source_uri,
            batch_id=batch_id,
            ingested_at=datetime.now(UTC),
        )

        parquet_data = table_to_parquet_bytes(raw_table)

        if not raw_table.equals(
            read_parquet_bytes(parquet_data)
        ):
            raise RuntimeError("Pre-upload validation failed.")

        upload_parquet_bytes(
            parquet_data=parquet_data,
            object_key=object_key,
        )

        status = "UPLOADED"

    stored_data = download_object_bytes(object_key)
    restored = read_parquet_bytes(stored_data)
    metadata = get_object_metadata(object_key)

    if restored.num_rows != source_table.num_rows:
        raise RuntimeError("Stored row count does not match.")

    if "_ingested_at" not in restored.column_names:
        raise RuntimeError("Missing ingestion timestamp.")

    ingested_at = restored["_ingested_at"][0].as_py()

    if ingested_at is None:
        raise RuntimeError("Invalid ingestion timestamp.")

    expected_table = append_sheet_metadata(
        table=source_table,
        entity=entity,
        source_uri=source_uri,
        batch_id=batch_id,
        ingested_at=ingested_at,
    )

    checks = {
        "schema_matches": expected_table.schema.equals(
            restored.schema
        ),
        "data_matches": expected_table.equals(restored),
        "row_count_matches": (
            source_table.num_rows == restored.num_rows
        ),
        "size_matches": (
            metadata["ContentLength"] == len(stored_data)
        ),
        "encryption_matches": (
            metadata.get("ServerSideEncryption") == "AES256"
        ),
    }

    if not all(checks.values()):
        failed = [
            name for name, passed in checks.items()
            if not passed
        ]

        raise RuntimeError(
            f"Validation failed for {entity}: {failed}"
        )

    result = {
        "entity": entity,
        "status": status,
        "rows": restored.num_rows,
        "columns": restored.num_columns,
        "null_keys": null_ids,
        "duplicate_keys": duplicate_ids,
        "bytes": len(stored_data),
        "s3_uri": f"s3://{RAW_DATA_BUCKET}/{object_key}",
        "validation": "PASSED",
    }

    logger.info(
        "%s | %s | rows=%s | validation=PASSED",
        status,
        entity,
        result["rows"],
    )

    return result


def main() -> None:
    """Run Google Sheets ingestion from the command line."""

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(message)s",
    )

    parser = argparse.ArgumentParser(
        description="Ingest Google Sheets snapshots into S3."
    )

    selection = parser.add_mutually_exclusive_group(
        required=True
    )

    selection.add_argument(
        "--entity",
        choices=list(GOOGLE_SHEETS_SCHEMAS),
    )

    selection.add_argument(
        "--all",
        action="store_true",
    )

    args = parser.parse_args()

    entities = (
        list(GOOGLE_SHEETS_SCHEMAS)
        if args.all
        else [args.entity]
    )

    results = []

    for entity in entities:
        results.append(ingest_google_sheet(entity))

    print("\n=== GOOGLE SHEETS INGESTION SUMMARY ===")

    for result in results:

        for key, value in result.items():
            print(f"{key}: {value}")

        print()

    print("Datasets processed:", len(results))

    print(
        "New uploads:",
        sum(r["status"] == "UPLOADED" for r in results),
    )

    print(
        "Snapshots skipped:",
        sum(r["status"] == "SKIPPED" for r in results),
    )

    print(
        "Total rows validated:",
        sum(r["rows"] for r in results),
    )

    print("GOOGLE SHEETS INGESTION: SUCCESS")


if __name__ == "__main__":
    main()
