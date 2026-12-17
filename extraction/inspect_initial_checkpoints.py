"""Inspect initial PostgreSQL data for checkpoint initialization."""

import pyarrow.compute as pc

from extraction.parquet_utils import read_parquet_bytes
from extraction.s3_utils import download_object_bytes
from extraction.schemas import POSTGRES_BUSINESS_KEYS


WATERMARK_COLUMNS = {
    "restaurants": "updated_at",
    "users": "updated_at",
    "orders": "updated_at",
    "payments": "updated_at",
    "couriers": "created_at",
    "order_items": "created_at",
}


def inspect_initial_checkpoints() -> None:
    """Inspect the validated initial PostgreSQL Parquet files."""

    total_rows = 0

    for entity, timestamp_column in WATERMARK_COLUMNS.items():

        object_key = (
            f"raw/postgres/{entity}/"
            "ingestion_date=2026-12-13/"
            "batch_id=initial-load-001/"
            f"{entity}.parquet"
        )

        parquet_data = download_object_bytes(object_key)
        table = read_parquet_bytes(parquet_data)

        business_key = POSTGRES_BUSINESS_KEYS[entity]

        timestamps = table[timestamp_column]

        min_timestamp = pc.min(timestamps).as_py()
        max_timestamp = pc.max(timestamps).as_py()

        distinct_keys = pc.count_distinct(
            table[business_key]
        ).as_py()

        strategy = (
            "watermark"
            if timestamp_column == "updated_at"
            else "snapshot_comparison"
        )

        print(f"\nENTITY: {entity}")
        print(f"STRATEGY: {strategy}")
        print(f"ROWS: {table.num_rows}")
        print(f"DISTINCT BUSINESS KEYS: {distinct_keys}")
        print(f"TIMESTAMP COLUMN: {timestamp_column}")
        print(f"NULL TIMESTAMPS: {timestamps.null_count}")
        print(f"MIN TIMESTAMP: {min_timestamp}")
        print(f"MAX TIMESTAMP: {max_timestamp}")
        print(f"SOURCE OBJECT: {object_key}")

        total_rows += table.num_rows

    print(f"\nTOTAL ROWS INSPECTED: {total_rows}")
    print("CHECKPOINT INSPECTION: COMPLETE")


if __name__ == "__main__":
    inspect_initial_checkpoints()