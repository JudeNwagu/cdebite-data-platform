"""Incremental ingestion of partitioned S3 Parquet datasets."""

import argparse
import hashlib
import logging
from datetime import datetime, timezone

import pyarrow as pa
import pyarrow.parquet as pq

from botocore.exceptions import ClientError

from extraction.config import (
    RAW_DATA_BUCKET,
    SOURCE_DATA_BUCKET,
)
from extraction.schemas import INGESTION_METADATA_FIELDS
from extraction.parquet_utils import table_to_parquet_bytes
from extraction.s3_source import (
    S3_SOURCE_ENTITIES,
    list_source_objects,
    download_source_object,
    parse_source_key,
)
from extraction.s3_utils import (
    upload_parquet_bytes,
    download_object_bytes,
    get_object_metadata,
)

logger = logging.getLogger(__name__)

def read_source_parquet(data: bytes) -> pa.Table:
    """Read one physical Parquet file without partition inference."""

    table = pq.ParquetFile(pa.BufferReader(data)).read()
    table.validate(full=True)

    return table

def append_ingestion_metadata(
    table: pa.Table,
    entity: str,
    source_uri: str,
    batch_id: str,
    ingested_at: datetime,
) -> pa.Table:
    """Append metadata without modifying the original columns."""

    values = {
        "_ingested_at": ingested_at,
        "_source_system": "s3",
        "_source_entity": entity,
        "_batch_id": batch_id,
        "_source_file": source_uri,
    }

    for field in INGESTION_METADATA_FIELDS:

        if field.name in table.column_names:
            raise ValueError(
                f"Metadata column already exists: {field.name}"
            )

        column = pa.array(
            [values[field.name]] * table.num_rows,
            type=field.type,
        )

        table = table.append_column(field, column)

    table.validate(full=True)

    return table

def find_destination_object(object_key: str) -> dict | None:
    """Return destination metadata, or None if the key is absent."""

    try:
        return get_object_metadata(object_key)

    except ClientError as error:

        status = error.response.get(
            "ResponseMetadata", {}
        ).get("HTTPStatusCode")

        if status == 404:
            return None

        raise

def validate_stored_object(
    source_table: pa.Table,
    object_key: str,
    source_uri: str,
    entity: str,
    batch_id: str,
) -> int:
    """Validate stored source values, schema and ingestion metadata."""

    metadata = get_object_metadata(object_key)
    stored_data = download_object_bytes(object_key)
    restored = read_source_parquet(stored_data)

    expected_columns = (
        source_table.column_names
        + [field.name for field in INGESTION_METADATA_FIELDS]
    )

    if restored.column_names != expected_columns:
        raise RuntimeError("Stored column inventory does not match.")

    restored_source = restored.select(source_table.column_names)

    if not source_table.equals(restored_source):
        raise RuntimeError("Stored source data does not match.")

    if metadata.get("ServerSideEncryption") != "AES256":
        raise RuntimeError("Unexpected storage encryption.")

    if metadata["ContentLength"] != len(stored_data):
        raise RuntimeError("Stored object size does not match.")

    for field in INGESTION_METADATA_FIELDS:

        if restored.schema.field(field.name) != field:
            raise RuntimeError(
                f"Unexpected metadata schema: {field.name}"
            )

        if not field.nullable and restored[field.name].null_count:
            raise RuntimeError(
                f"Missing ingestion metadata: {field.name}"
            )

    expected_values = {
        "_source_file": source_uri,
        "_source_entity": entity,
        "_source_system": "s3",
        "_batch_id": batch_id,
    }

    for name, expected in expected_values.items():

        if any(
            value != expected
            for value in restored[name].to_pylist()
        ):
            raise RuntimeError(f"Invalid metadata values: {name}")

    return len(stored_data)

def ingest_source_object(
    entity: str,
    source_key: str,
    expected_schema: pa.Schema | None = None,
) -> dict:
    """Ingest one source object without duplicating unchanged data."""

    partition_date, filename = parse_source_key(
        source_key,
        entity,
    )

    source_data = download_source_object(source_key)

    source_version = hashlib.sha256(
        source_data
    ).hexdigest()

    source_table = read_source_parquet(source_data)

    if expected_schema is not None:
        if not source_table.schema.equals(expected_schema):
            raise RuntimeError(
                f"Unexpected source schema: {source_key}"
            )

    source_uri = (
        f"s3://{SOURCE_DATA_BUCKET}/{source_key}"
    )

    batch_id = f"s3-{source_version}"

    destination_key = (
        f"raw/{entity}/"
        f"year={partition_date.year:04d}/"
        f"month={partition_date.month:02d}/"
        f"day={partition_date.day:02d}/"
        f"source_version={source_version}/"
        f"{filename}"
    )

    existing = find_destination_object(destination_key)

    if existing is not None:

        status = "SKIPPED"

        logger.info(
            "Source version already stored: %s",
            source_key,
        )

    else:

        ingested_at = datetime.now(timezone.utc)

        raw_table = append_ingestion_metadata(
            table=source_table,
            entity=entity,
            source_uri=source_uri,
            batch_id=batch_id,
            ingested_at=ingested_at,
        )

        parquet_data = table_to_parquet_bytes(raw_table)

        restored = read_source_parquet(parquet_data)

        if not raw_table.equals(restored):
            raise RuntimeError(
                f"Pre-upload validation failed: {source_key}"
            )

        upload_parquet_bytes(
            parquet_data=parquet_data,
            object_key=destination_key,
        )

        status = "UPLOADED"

    size_bytes = validate_stored_object(
        source_table=source_table,
        object_key=destination_key,
        source_uri=source_uri,
        entity=entity,
        batch_id=batch_id,
    )

    logger.info(
        "%s | %s | rows=%s | validation=PASSED",
        status,
        source_key,
        source_table.num_rows,
    )

    return {
        "entity": entity,
        "source_key": source_key,
        "source_version": source_version,
        "partition_date": partition_date.isoformat(),
        "row_count": source_table.num_rows,
        "size_bytes": size_bytes,
        "status": status,
        "validation": "PASSED",
        "source_schema": source_table.schema,
        "s3_uri": f"s3://{RAW_DATA_BUCKET}/{destination_key}",
    }

def ingest_s3_entity(
    entity: str,
    limit: int | None = None,
) -> dict:
    """Discover and ingest source objects for one entity."""

    source_keys = list_source_objects(entity)

    discovered_count = len(source_keys)

    if not source_keys:
        raise RuntimeError(f"No source files found for {entity}")

    if limit is not None:

        if limit < 1:
            raise ValueError("Limit must be greater than zero.")

        source_keys = source_keys[:limit]

    results = []
    expected_schema = None

    for source_key in source_keys:

        result = ingest_source_object(
            entity,
            source_key,
            expected_schema,
        )

        if expected_schema is None:
            expected_schema = result["source_schema"]

        results.append(result)

    return {
        "entity": entity,
        "files_discovered": discovered_count,
        "files_processed": len(results),
        "files_uploaded": sum(
            item["status"] == "UPLOADED"
            for item in results
        ),
        "files_skipped": sum(
            item["status"] == "SKIPPED"
            for item in results
        ),
        "total_rows": sum(
            item["row_count"] for item in results
        ),
        "total_bytes": sum(
            item["size_bytes"] for item in results
        ),
        "validation": "PASSED",
    }

def main() -> None:
    """Execute the partitioned S3 ingestion pipeline."""

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(message)s",
    )

    parser = argparse.ArgumentParser(
        description="Ingest partitioned S3 Parquet datasets."
    )

    selection = parser.add_mutually_exclusive_group(
        required=True
    )

    selection.add_argument(
        "--entity",
        choices=S3_SOURCE_ENTITIES,
    )

    selection.add_argument(
        "--all",
        action="store_true",
    )

    parser.add_argument(
        "--limit",
        type=int,
        help="Maximum files to process per entity.",
    )

    args = parser.parse_args()

    entities = (
        S3_SOURCE_ENTITIES
        if args.all
        else [args.entity]
    )

    results = []

    for entity in entities:

        result = ingest_s3_entity(
            entity=entity,
            limit=args.limit,
        )

        results.append(result)

    print("\n=== S3 INGESTION SUMMARY ===")

    for result in results:

        for key, value in result.items():
            print(f"{key}: {value}")

        print()

    print(
        "Total files uploaded:",
        sum(r["files_uploaded"] for r in results),
    )

    print(
        "Total files skipped:",
        sum(r["files_skipped"] for r in results),
    )

    print(
        "Total rows validated:",
        sum(r["total_rows"] for r in results),
    )

    print("S3 SOURCE INGESTION: SUCCESS")

if __name__ == "__main__":
    main()