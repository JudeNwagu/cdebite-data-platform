"""Discover and load raw S3 Parquet files into Snowflake."""

import argparse
import logging

import boto3

from extraction.config import AWS_REGION, RAW_DATA_BUCKET
from extraction.load_snowflake import load_parquet_file
from extraction.schemas import (
    POSTGRES_SCHEMAS,
    GOOGLE_SHEETS_SCHEMAS,
)


logger = logging.getLogger(__name__)


ENTITY_PREFIXES = {
    **{
        entity: f"raw/postgres/{entity}/"
        for entity in POSTGRES_SCHEMAS
    },
    **{
        entity: f"raw/google_sheets/{entity}/"
        for entity in GOOGLE_SHEETS_SCHEMAS
    },
    "app_events": "raw/app_events/",
    "driver_gps_pings": "raw/driver_gps_pings/",
}


def discover_parquet_files(entity: str) -> list[str]:
    """Discover all Parquet files belonging to an entity."""

    if entity not in ENTITY_PREFIXES:
        raise ValueError(f"Unsupported entity: {entity}")

    s3 = boto3.client("s3", region_name=AWS_REGION)

    paginator = s3.get_paginator("list_objects_v2")

    keys = []

    for page in paginator.paginate(
        Bucket=RAW_DATA_BUCKET,
        Prefix=ENTITY_PREFIXES[entity],
    ):
        for obj in page.get("Contents", []):

            key = obj["Key"]

            if key.endswith(".parquet"):
                keys.append(key)

    return sorted(keys)


def load_all(entities: list[str], dry_run: bool = False):
    """Discover and sequentially load selected entities."""

    inventory = {
        entity: discover_parquet_files(entity)
        for entity in entities
    }

    print("\nSOURCE FILE INVENTORY")

    for entity, keys in inventory.items():

        print(f"{entity}: {len(keys)} files")

        if not keys:
            raise RuntimeError(
                f"No Parquet files found for {entity}."
            )

    total_files = sum(
        len(keys) for keys in inventory.values()
    )

    print("\nTOTAL FILES DISCOVERED:", total_files)

    if dry_run:
        print("DRY RUN COMPLETE - NO DATA LOADED")
        return inventory

    summary = {
        "entities": len(entities),
        "files_discovered": total_files,
        "files_loaded": 0,
        "files_skipped": 0,
        "rows_loaded": 0,
        "rows_accounted_for": 0,
    }

    for entity, keys in inventory.items():

        print(f"\nPROCESSING ENTITY: {entity}")

        entity_rows = 0

        for key in keys:

            try:
                result = load_parquet_file(entity, key)

            except Exception:
                logger.exception(
                    "Loading failed for %s: %s",
                    entity,
                    key,
                )
                raise

            status = result["status"]

            if status == "LOADED":
                summary["files_loaded"] += 1

            elif status == "SKIPPED":
                summary["files_skipped"] += 1

            else:
                raise RuntimeError(
                    f"Unexpected loading status: {status}"
                )

            summary["rows_loaded"] += result["rows_loaded"]

            summary["rows_accounted_for"] += (
                result["expected_rows"]
            )

            entity_rows += result["expected_rows"]

        print(f"ENTITY COMPLETE: {entity}")
        print(f"ROWS ACCOUNTED FOR: {entity_rows}")

    print("\nBULK LOADING SUMMARY")

    for name, value in summary.items():
        print(f"{name}: {value}")

    return summary


def main():
    """Command-line entry point."""

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(message)s",
    )

    parser = argparse.ArgumentParser(
        description="Load raw Parquet files into Snowflake."
    )

    selection = parser.add_mutually_exclusive_group(
        required=True
    )

    selection.add_argument(
        "--all",
        action="store_true",
    )

    selection.add_argument(
        "--entity",
        choices=sorted(ENTITY_PREFIXES),
    )

    parser.add_argument(
        "--dry-run",
        action="store_true",
    )

    args = parser.parse_args()

    entities = (
        sorted(ENTITY_PREFIXES)
        if args.all
        else [args.entity]
    )

    load_all(entities, dry_run=args.dry_run)


if __name__ == "__main__":
    main()