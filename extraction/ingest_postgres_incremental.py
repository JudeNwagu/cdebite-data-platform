"""Integrated incremental PostgreSQL-to-S3 ingestion."""

import argparse
import hashlib

from datetime import datetime, timezone

from extraction.checkpoints import read_checkpoint
from extraction.change_detection import detect_changes
from extraction.postgres_state import reconstruct_latest_state
from extraction.postgres_recovery import (
    get_next_batch_identity,
    recover_pending_batch,
)
from extraction.postgres_incremental import (
    WATERMARK_ENTITIES,
    SNAPSHOT_ENTITIES,
    extract_incremental_records,
    extract_snapshot_records,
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
from extraction.schemas import POSTGRES_SCHEMAS


def validate_checkpoint(entity, checkpoint, etag):
    """Validate the checkpoint and its referenced raw object."""

    if checkpoint is None or etag is None:
        raise RuntimeError(
            f"Missing checkpoint: {entity}"
        )

    raw_data = download_object_bytes(
        checkpoint["last_raw_object_key"]
    )

    checksum = hashlib.sha256(
        raw_data
    ).hexdigest()

    if checksum != checkpoint["last_raw_object_sha256"]:
        raise RuntimeError(
            f"Checkpoint raw checksum mismatch: {entity}"
        )


def ingest_incremental_entity(
    entity: str,
    dry_run: bool = True,
) -> dict:
    """Recover, extract, compare and persist changed records."""

    if entity not in POSTGRES_SCHEMAS:
        raise ValueError(
            f"Unsupported entity: {entity}"
        )

    checkpoint, etag = read_checkpoint(
        "postgres",
        entity,
    )

    validate_checkpoint(
        entity,
        checkpoint,
        etag,
    )

    result = {
        "entity": entity,
        "extracted_rows": 0,
        "inserted": 0,
        "updated": 0,
        "unchanged": 0,
        "missing": 0,
        "rows_written": 0,
        "files_written": 0,
        "recovered_rows": 0,
        "batches_recovered": 0,
        "checkpoint_advanced": False,
        "status": "PENDING",
    }

    # Recover an interrupted batch before extracting new data.

    recovery = recover_pending_batch(
        entity=entity,
        checkpoint=checkpoint,
        etag=etag,
        dry_run=dry_run,
    )

    if recovery is not None:

        result["recovered_rows"] = recovery[
            "recovered_rows"
        ]

        if dry_run:
            result["status"] = "RECOVERY_PLANNED"
            return result

        checkpoint = recovery["checkpoint"]
        etag = recovery["etag"]

        result["batches_recovered"] = 1
        result["checkpoint_advanced"] = True

        print(
            f"Recovered pending batch: {entity}"
        )

    # Reconstruct the latest known source state.

    previous_state = reconstruct_latest_state(
        entity
    )

    full_snapshot = entity in SNAPSHOT_ENTITIES

    if full_snapshot:

        extraction = extract_snapshot_records(
            entity
        )

    elif entity in WATERMARK_ENTITIES:

        watermark = datetime.fromisoformat(
            checkpoint["watermark_value"]
        )

        extraction = extract_incremental_records(
            entity,
            watermark,
        )

    else:
        raise ValueError(
            f"Unknown extraction strategy: {entity}"
        )

    # Identify inserted and modified records.

    changes = detect_changes(
        entity=entity,
        current_records=extraction["records"],
        previous_table=previous_state["table"],
        full_snapshot=full_snapshot,
    )

    changed_records = changes["changed_records"]

    result.update({
        "extracted_rows": extraction["row_count"],
        "inserted": changes["inserted_count"],
        "updated": changes["updated_count"],
        "unchanged": changes["unchanged_count"],
        "missing": changes["missing_count"],
    })

    if changes["missing_count"]:
        print(
            f"WARNING: {entity} has "
            f"{changes['missing_count']} missing keys. "
            "Historical records will be retained."
        )

    if not changed_records:

        result["status"] = (
            "RECOVERED_NO_CHANGES"
            if result["batches_recovered"]
            else "NO_CHANGES"
        )

        return result

    if dry_run:
        result["status"] = "CHANGES_PLANNED"
        return result

    # Generate a retry-stable batch identifier.

    batch_id, object_key = get_next_batch_identity(
        entity,
        checkpoint,
    )

    ingested_at = datetime.now(timezone.utc)

    arrow_table = build_postgres_arrow_table(
        records=changed_records,
        table_name=entity,
        batch_id=batch_id,
        ingested_at=ingested_at,
    )

    parquet_data = table_to_parquet_bytes(
        arrow_table
    )

    local_table = read_parquet_bytes(
        parquet_data
    )

    if not arrow_table.equals(local_table):
        raise RuntimeError(
            f"Local Parquet validation failed: {entity}"
        )

    # Persist the raw batch without overwriting existing data.

    upload_parquet_bytes(
        parquet_data=parquet_data,
        object_key=object_key,
    )

    restored_data = download_object_bytes(
        object_key
    )

    restored_table = read_parquet_bytes(
        restored_data
    )

    metadata = get_object_metadata(
        object_key
    )

    checks = {
        "bytes_match": restored_data == parquet_data,
        "data_match": restored_table.equals(arrow_table),
        "schema_match": restored_table.schema.equals(
            arrow_table.schema
        ),
        "row_count_match": (
            restored_table.num_rows == len(changed_records)
        ),
        "size_match": (
            metadata["ContentLength"] == len(parquet_data)
        ),
        "encryption_match": (
            metadata.get("ServerSideEncryption") == "AES256"
        ),
    }

    if not all(checks.values()):

        failed = [
            name
            for name, passed in checks.items()
            if not passed
        ]

        raise RuntimeError(
            f"Raw validation failed: {entity}: {failed}"
        )

    # Commit the validated batch through the recovery module.
    # This uses the same checkpoint logic for normal writes
    # and interrupted-write recovery.

    committed = recover_pending_batch(
        entity=entity,
        checkpoint=checkpoint,
        etag=etag,
        dry_run=False,
    )

    if committed is None:
        raise RuntimeError(
            f"Uploaded batch could not be committed: {entity}"
        )

    if committed["object_key"] != object_key:
        raise RuntimeError(
            f"Committed batch identity mismatch: {entity}"
        )

    result.update({
        "rows_written": len(changed_records),
        "files_written": 1,
        "checkpoint_advanced": True,
        "status": "SUCCESS",
        "object_key": object_key,
    })

    return result


def run_incremental_ingestion(
    entities: list[str],
    dry_run: bool = True,
) -> dict:
    """Execute incremental ingestion for selected entities."""

    results = []

    for entity in entities:

        result = ingest_incremental_entity(
            entity=entity,
            dry_run=dry_run,
        )

        results.append(result)

        print(f"\nENTITY: {entity}")

        for key, value in result.items():
            if key != "entity":
                print(f"{key}: {value}")

    summary = {
        "entities": len(results),
        "inserted": sum(r["inserted"] for r in results),
        "updated": sum(r["updated"] for r in results),
        "unchanged": sum(r["unchanged"] for r in results),
        "missing": sum(r["missing"] for r in results),
        "rows_written": sum(
            r["rows_written"] for r in results
        ),
        "files_written": sum(
            r["files_written"] for r in results
        ),
        "recovered_rows": sum(
            r["recovered_rows"] for r in results
        ),
        "batches_recovered": sum(
            r["batches_recovered"] for r in results
        ),
        "checkpoints_advanced": sum(
            r["checkpoint_advanced"] for r in results
        ),
        "dry_run": dry_run,
    }

    print("\nINCREMENTAL INGESTION SUMMARY")

    for key, value in summary.items():
        print(f"{key}: {value}")

    return summary


def main() -> None:

    parser = argparse.ArgumentParser(
        description="Incremental PostgreSQL ingestion."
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
        choices=sorted(POSTGRES_SCHEMAS),
    )

    parser.add_argument(
        "--apply",
        action="store_true",
        help="Persist changed records and checkpoints.",
    )

    args = parser.parse_args()

    entities = (
        sorted(POSTGRES_SCHEMAS)
        if args.all
        else [args.entity]
    )

    run_incremental_ingestion(
        entities=entities,
        dry_run=not args.apply,
    )


if __name__ == "__main__":
    main()