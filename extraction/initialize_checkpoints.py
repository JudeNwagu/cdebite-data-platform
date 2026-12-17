"""Initialize PostgreSQL checkpoints from validated raw data."""

import argparse
import hashlib
from datetime import datetime, timezone

import pyarrow.compute as pc

from extraction.checkpoints import (
    read_checkpoint,
    write_checkpoint,
)
from extraction.parquet_utils import read_parquet_bytes
from extraction.s3_utils import download_object_bytes
from extraction.schemas import POSTGRES_BUSINESS_KEYS


WATERMARK_ENTITIES = {
    "restaurants",
    "users",
    "orders",
    "payments",
}

EXPECTED_ROWS = {
    "restaurants": 120,
    "users": 2000,
    "orders": 15500,
    "payments": 17327,
    "couriers": 150,
    "order_items": 38754,
}


def build_initial_checkpoint(entity: str) -> dict:
    """Derive initial checkpoint state from stored Parquet."""

    object_key = (
        f"raw/postgres/{entity}/"
        "ingestion_date=2026-12-13/"
        "batch_id=initial-load-001/"
        f"{entity}.parquet"
    )

    parquet_data = download_object_bytes(object_key)
    table = read_parquet_bytes(parquet_data)

    if table.num_rows != EXPECTED_ROWS[entity]:
        raise RuntimeError(
            f"Unexpected initial row count: {entity}"
        )

    business_key = POSTGRES_BUSINESS_KEYS[entity]
    identifiers = table[business_key]

    if identifiers.null_count:
        raise RuntimeError(
            f"Null business identifiers: {entity}"
        )

    distinct_keys = pc.count_distinct(
        identifiers
    ).as_py()

    if distinct_keys != table.num_rows:
        raise RuntimeError(
            f"Duplicate business identifiers: {entity}"
        )

    strategy = (
        "watermark"
        if entity in WATERMARK_ENTITIES
        else "snapshot_comparison"
    )

    watermark_column = None
    watermark_value = None

    if strategy == "watermark":
        watermark_column = "updated_at"

        timestamps = table[watermark_column]

        if timestamps.null_count:
            raise RuntimeError(
                f"Null watermark timestamps: {entity}"
            )

        watermark_value = pc.max(
            timestamps
        ).as_py().isoformat()

    return {
        "schema_version": 1,
        "source_system": "postgres",
        "entity": entity,
        "strategy": strategy,
        "business_key": business_key,
        "watermark_column": watermark_column,
        "watermark_value": watermark_value,
        "last_raw_object_key": object_key,
        "last_raw_object_sha256": hashlib.sha256(
            parquet_data
        ).hexdigest(),
        "last_batch_id": "initial-load-001",
        "last_batch_row_count": table.num_rows,
        "checkpoint_updated_at": datetime.now(
            timezone.utc
        ).isoformat(),
    }


def initialize_checkpoints(
    dry_run: bool = True,
) -> None:
    """Create missing checkpoints without resetting existing ones."""

    created = 0
    skipped = 0
    planned = 0

    for entity in EXPECTED_ROWS:

        existing, _ = read_checkpoint(
            "postgres",
            entity,
        )

        if existing is not None:
            print(f"\nENTITY: {entity}")
            print("STATUS: SKIPPED - checkpoint exists")
            skipped += 1
            continue

        checkpoint = build_initial_checkpoint(entity)

        print(f"\nENTITY: {entity}")
        print("STRATEGY:", checkpoint["strategy"])
        print("ROWS:", checkpoint["last_batch_row_count"])
        print("WATERMARK:", checkpoint["watermark_value"])

        if dry_run:
            print("STATUS: PLANNED")
            planned += 1
            continue

        etag = write_checkpoint(
            source_system="postgres",
            entity=entity,
            checkpoint=checkpoint,
        )

        restored, restored_etag = read_checkpoint(
            "postgres",
            entity,
        )

        if restored != checkpoint or restored_etag != etag:
            raise RuntimeError(
                f"Checkpoint verification failed: {entity}"
            )

        created += 1
        print("STATUS: CREATED AND VERIFIED")

    print("\nCHECKPOINT INITIALIZATION SUMMARY")
    print("Checkpoints planned:", planned)
    print("Checkpoints created:", created)
    print("Checkpoints skipped:", skipped)
    print("Dry run:", dry_run)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Initialize PostgreSQL checkpoints."
    )

    parser.add_argument(
        "--apply",
        action="store_true",
        help="Persist missing checkpoints to S3.",
    )

    args = parser.parse_args()

    initialize_checkpoints(
        dry_run=not args.apply
    )


if __name__ == "__main__":
    main()