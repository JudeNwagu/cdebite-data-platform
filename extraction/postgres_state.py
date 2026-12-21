"""Reconstruct the latest known PostgreSQL record state."""

import boto3
import pyarrow as pa

from extraction.config import (
    AWS_REGION,
    RAW_DATA_BUCKET,
)
from extraction.parquet_utils import read_parquet_bytes
from extraction.s3_utils import download_object_bytes
from extraction.schemas import (
    POSTGRES_BUSINESS_KEYS,
    POSTGRES_SCHEMAS,
)


def discover_postgres_objects(entity: str) -> list[str]:
    """Discover stored Parquet files for a PostgreSQL entity."""

    if entity not in POSTGRES_SCHEMAS:
        raise ValueError(
            f"Unsupported PostgreSQL entity: {entity}"
        )

    client = boto3.client(
        "s3",
        region_name=AWS_REGION,
    )

    paginator = client.get_paginator(
        "list_objects_v2"
    )

    objects = []

    for page in paginator.paginate(
        Bucket=RAW_DATA_BUCKET,
        Prefix=f"raw/postgres/{entity}/",
    ):

        for item in page.get("Contents", []):

            key = item["Key"]

            if key.endswith(".parquet"):
                objects.append(key)

    return sorted(objects)


def reconstruct_latest_state(entity: str) -> dict:
    """Reconstruct latest known records from raw history."""

    if entity not in POSTGRES_SCHEMAS:
        raise ValueError(
            f"Unsupported PostgreSQL entity: {entity}"
        )

    object_keys = discover_postgres_objects(entity)

    if not object_keys:
        raise RuntimeError(
            f"No stored raw files for {entity}"
        )

    source_schema = POSTGRES_SCHEMAS[entity]
    business_key = POSTGRES_BUSINESS_KEYS[entity]

    latest_records = {}
    latest_versions = {}

    total_raw_rows = 0

    for object_key in object_keys:

        raw_data = download_object_bytes(
            object_key
        )

        table = read_parquet_bytes(raw_data)

        total_raw_rows += table.num_rows

        seen_keys = set()

        for record in table.to_pylist():

            identifier = record[business_key]
            ingested_at = record["_ingested_at"]

            if identifier is None:
                raise RuntimeError(
                    f"Null business key in {entity}"
                )

            if identifier in seen_keys:
                raise RuntimeError(
                    f"Duplicate business key in {object_key}"
                )

            seen_keys.add(identifier)

            if ingested_at is None:
                raise RuntimeError(
                    f"Missing ingestion timestamp: {entity}"
                )

            source_record = {
                name: record[name]
                for name in source_schema.names
            }

            previous_version = latest_versions.get(
                identifier
            )

            if (
                previous_version is None
                or ingested_at > previous_version
            ):

                latest_records[identifier] = (
                    source_record
                )

                latest_versions[identifier] = (
                    ingested_at
                )

            elif (
                ingested_at == previous_version
                and latest_records[identifier] != source_record
            ):
                raise RuntimeError(
                    "Conflicting records with identical "
                    f"ingestion timestamps: {entity}"
                )

    ordered_records = [
        latest_records[identifier]
        for identifier in sorted(latest_records)
    ]

    latest_table = pa.Table.from_pylist(
        ordered_records,
        schema=source_schema,
    )

    latest_table.validate(full=True)

    return {
        "entity": entity,
        "files_processed": len(object_keys),
        "total_raw_rows": total_raw_rows,
        "latest_row_count": latest_table.num_rows,
        "historical_versions": (
            total_raw_rows - latest_table.num_rows
        ),
        "table": latest_table,
    }