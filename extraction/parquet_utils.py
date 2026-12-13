"""Reusable raw-data Parquet conversion utilities."""

from datetime import datetime, timezone
from uuid import UUID

import pyarrow as pa
import pyarrow.parquet as pq

from extraction.schemas import (
    INGESTION_METADATA_FIELDS,
    POSTGRES_SCHEMAS,
)


def build_postgres_arrow_table(
    records: list[dict],
    table_name: str,
    batch_id: str,
    ingested_at: datetime,
) -> pa.Table:
    """Convert PostgreSQL records into a typed Arrow table."""

    if table_name not in POSTGRES_SCHEMAS:
        raise ValueError(f"No schema defined for {table_name}")

    if not batch_id:
        raise ValueError("Batch ID must not be empty.")

    if ingested_at.utcoffset() is None:
        raise ValueError("Ingestion timestamp must be timezone-aware.")

    source_schema = POSTGRES_SCHEMAS[table_name]
    expected_columns = set(source_schema.names)

    raw_schema = pa.schema(
        list(source_schema) + INGESTION_METADATA_FIELDS
    )

    prepared_records = []

    for record in records:

        if set(record) != expected_columns:
            raise ValueError(
                f"Unexpected source columns in {table_name}"
            )

        prepared_record = {}

        for field in source_schema:

            value = record[field.name]

            if value is None and not field.nullable:
                raise ValueError(
                    f"Unexpected null in {field.name}"
                )

            if isinstance(value, UUID):
                value = str(value)

            prepared_record[field.name] = value

        prepared_record.update({
            "_ingested_at": ingested_at.astimezone(timezone.utc),
            "_source_system": "postgres",
            "_source_entity": table_name,
            "_batch_id": batch_id,
            "_source_file": None,
        })

        prepared_records.append(prepared_record)

    table = pa.Table.from_pylist(
        prepared_records,
        schema=raw_schema,
    )

    table.validate(full=True)

    return table


def table_to_parquet_bytes(table: pa.Table) -> bytes:
    """Serialise an Arrow table into Parquet bytes."""

    sink = pa.BufferOutputStream()

    pq.write_table(
        table,
        sink,
        compression="snappy",
    )

    return sink.getvalue().to_pybytes()


def read_parquet_bytes(parquet_data: bytes) -> pa.Table:
    """Read and validate an in-memory Parquet file."""

    table = pq.read_table(
        pa.BufferReader(parquet_data)
    )

    table.validate(full=True)

    return table