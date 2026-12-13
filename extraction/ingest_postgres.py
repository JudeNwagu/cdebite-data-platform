"""Reusable PostgreSQL-to-S3 full-load ingestion pipeline."""

import argparse
import logging
from datetime import date, datetime, timezone

from extraction.postgres import extract_table
from extraction.schemas import (
    POSTGRES_SCHEMAS,
    POSTGRES_BUSINESS_KEYS,
)
from extraction.parquet_utils import (
    build_postgres_arrow_table,
    table_to_parquet_bytes,
    read_parquet_bytes,
)
from extraction.s3_utils import (
    upload_parquet_bytes,
    download_object_bytes,
    get_object_metadata,
)


logger = logging.getLogger(__name__)


def ingest_postgres_table(
    table_name: str,
    batch_id: str,
    ingested_at: datetime,
) -> dict:
    """Extract, convert, upload and validate a PostgreSQL table."""

    if table_name not in POSTGRES_SCHEMAS:
        raise ValueError(f"Unsupported table: {table_name}")

    if not batch_id or "/" in batch_id:
        raise ValueError("Invalid batch identifier.")

    if ingested_at.utcoffset() is None:
        raise ValueError("Ingestion timestamp must be timezone-aware.")

    ingested_at = ingested_at.astimezone(timezone.utc)
    ingestion_date = ingested_at.date().isoformat()

    object_key = (
        f"raw/postgres/{table_name}/"
        f"ingestion_date={ingestion_date}/"
        f"batch_id={batch_id}/"
        f"{table_name}.parquet"
    )

    logger.info("Starting ingestion: %s", table_name)

    # Extract source records
    records = extract_table(table_name)

    if not records:
        raise RuntimeError(
            f"No source records extracted for {table_name}."
        )

    logger.info("Extracted rows: %s", len(records))

    # Check business identifiers without removing source records
    business_key = POSTGRES_BUSINESS_KEYS[table_name]

    identifiers = [
        record[business_key]
        for record in records
    ]

    non_null_ids = [
        value for value in identifiers
        if value is not None
    ]

    null_ids = len(identifiers) - len(non_null_ids)

    duplicate_ids = (
        len(non_null_ids) - len(set(non_null_ids))
    )

    if null_ids or duplicate_ids:
        logger.warning(
            "Business key issues in %s: nulls=%s, duplicates=%s",
            table_name,
            null_ids,
            duplicate_ids,
        )

    # Convert records into an explicitly typed Arrow table
    arrow_table = build_postgres_arrow_table(
        records=records,
        table_name=table_name,
        batch_id=batch_id,
        ingested_at=ingested_at,
    )

    parquet_data = table_to_parquet_bytes(arrow_table)

    # Validate before uploading
    local_table = read_parquet_bytes(parquet_data)

    if not arrow_table.equals(local_table):
        raise RuntimeError(
            f"Pre-upload validation failed for {table_name}."
        )

    # Store raw data in S3
    s3_uri = upload_parquet_bytes(
        parquet_data=parquet_data,
        object_key=object_key,
    )

    # Validate persisted object
    metadata = get_object_metadata(object_key)
    downloaded_data = download_object_bytes(object_key)
    restored_table = read_parquet_bytes(downloaded_data)

    checks = {
        "bytes_match": parquet_data == downloaded_data,
        "row_count_matches": (
            len(records) == restored_table.num_rows
        ),
        "schema_matches": arrow_table.schema.equals(
            restored_table.schema
        ),
        "data_matches": arrow_table.equals(restored_table),
        "size_matches": (
            metadata["ContentLength"] == len(parquet_data)
        ),
        "encryption_matches": (
            metadata.get("ServerSideEncryption") == "AES256"
        ),
    }

    if not all(checks.values()):
        failed_checks = [
            name for name, passed in checks.items()
            if not passed
        ]

        raise RuntimeError(
            f"S3 validation failed for {table_name}: "
            f"{failed_checks}"
        )

    result = {
        "table_name": table_name,
        "batch_id": batch_id,
        "row_count": restored_table.num_rows,
        "column_count": restored_table.num_columns,
        "null_business_keys": null_ids,
        "duplicate_business_keys": duplicate_ids,
        "size_bytes": len(parquet_data),
        "s3_uri": s3_uri,
        "validation": "PASSED",
    }

    logger.info(
        "Ingestion completed: %s | rows=%s | bytes=%s",
        table_name,
        result["row_count"],
        result["size_bytes"],
    )

    return result


def main() -> None:
    """Run PostgreSQL ingestion from the command line."""

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(message)s",
    )

    parser = argparse.ArgumentParser(
        description="Ingest PostgreSQL tables into S3."
    )

    selection = parser.add_mutually_exclusive_group(required=True)

    selection.add_argument(
        "--table",
        choices=sorted(POSTGRES_SCHEMAS),
        help="Ingest one PostgreSQL table.",
    )

    selection.add_argument(
        "--all",
        action="store_true",
        help="Ingest all PostgreSQL tables.",
    )

    parser.add_argument(
        "--skip",
        nargs="*",
        choices=sorted(POSTGRES_SCHEMAS),
        default=[],
        help="Tables to exclude from ingestion.",
    )

    parser.add_argument(
        "--batch-id",
        required=True,
        help="Identifier for this ingestion batch.",
    )

    parser.add_argument(
        "--ingested-at",
        required=True,
        help="Timezone-aware ISO 8601 ingestion timestamp.",
    )

    args = parser.parse_args()

    ingested_at = datetime.fromisoformat(args.ingested_at)

    if ingested_at.utcoffset() is None:
        parser.error("--ingested-at must include a timezone.")

    tables = (
        list(POSTGRES_SCHEMAS)
        if args.all
        else [args.table]
    )

    tables = [
        table for table in tables
        if table not in args.skip
    ]

    if not tables:
        parser.error("No tables selected for ingestion.")

    results = []

    for table_name in tables:
        result = ingest_postgres_table(
            table_name=table_name,
            batch_id=args.batch_id,
            ingested_at=ingested_at,
        )

        results.append(result)

    print("\n=== INGESTION SUMMARY ===")

    for result in results:
        print(
            f"{result['table_name']} | "
            f"rows={result['row_count']} | "
            f"columns={result['column_count']} | "
            f"null_keys={result['null_business_keys']} | "
            f"duplicate_keys={result['duplicate_business_keys']} | "
            f"bytes={result['size_bytes']} | "
            f"validation={result['validation']}"
        )

        print("S3 URI:", result["s3_uri"])

    total_rows = sum(
        result["row_count"]
        for result in results
    )

    print("\nTables ingested:", len(results))
    print("Total rows ingested:", total_rows)
    print("POSTGRESQL INGESTION: SUCCESS")


if __name__ == "__main__":
    main()
