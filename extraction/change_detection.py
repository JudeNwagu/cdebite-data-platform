"""Record-level change detection for PostgreSQL ingestion."""

from datetime import datetime, timezone

import pyarrow as pa

from extraction.parquet_utils import (
    build_postgres_arrow_table,
)
from extraction.schemas import (
    POSTGRES_BUSINESS_KEYS,
    POSTGRES_SCHEMAS,
)


def normalize_records(
    entity: str,
    records: list[dict],
) -> pa.Table:
    """Normalize source records using existing Arrow schemas."""

    table = build_postgres_arrow_table(
        records=records,
        table_name=entity,
        batch_id="comparison-only",
        ingested_at=datetime.now(timezone.utc),
    )

    return table.select(
        POSTGRES_SCHEMAS[entity].names
    )


def build_record_index(
    entity: str,
    table: pa.Table,
) -> dict:
    """Index source records by their business identifiers."""

    business_key = POSTGRES_BUSINESS_KEYS[entity]

    source_table = table.select(
        POSTGRES_SCHEMAS[entity].names
    )

    index = {}

    for record in source_table.to_pylist():

        identifier = record[business_key]

        if identifier is None:
            raise RuntimeError(
                f"Null business key in {entity}"
            )

        if identifier in index:
            raise RuntimeError(
                f"Duplicate business key in {entity}"
            )

        index[identifier] = record

    return index


def detect_changes(
    entity: str,
    current_records: list[dict],
    previous_table: pa.Table,
    full_snapshot: bool = False,
) -> dict:
    """Compare current records with previously stored values."""

    current_table = normalize_records(
        entity,
        current_records,
    )

    current_index = build_record_index(
        entity,
        current_table,
    )

    previous_index = build_record_index(
        entity,
        previous_table,
    )

    inserted = []
    updated = []
    unchanged = 0

    for identifier, record in current_index.items():

        previous_record = previous_index.get(
            identifier
        )

        if previous_record is None:
            inserted.append(record)

        elif previous_record != record:
            updated.append(record)

        else:
            unchanged += 1

    missing = []

    if full_snapshot:
        missing = sorted(
            set(previous_index)
            - set(current_index)
        )

    return {
        "entity": entity,
        "current_rows": len(current_index),
        "previous_rows": len(previous_index),
        "inserted_count": len(inserted),
        "updated_count": len(updated),
        "unchanged_count": unchanged,
        "missing_count": len(missing),
        "inserted_records": inserted,
        "updated_records": updated,
        "changed_records": inserted + updated,
        "missing_business_keys": missing,
    }