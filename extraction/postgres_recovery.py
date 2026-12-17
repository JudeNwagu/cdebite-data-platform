"""Recover interrupted PostgreSQL incremental batches."""

import hashlib

from datetime import datetime, timezone

from botocore.exceptions import ClientError

from extraction.checkpoints import (
    read_checkpoint,
    write_checkpoint,
)
from extraction.parquet_utils import (
    build_postgres_arrow_table,
    read_parquet_bytes,
)
from extraction.schemas import (
    POSTGRES_SCHEMAS,
    POSTGRES_BUSINESS_KEYS,
)
from extraction.s3_utils import (
    download_object_bytes,
    get_object_metadata,
)


def get_next_batch_identity(entity, checkpoint):
    """Derive a stable batch identity from the checkpoint."""

    seed = (
        entity
        + "|"
        + checkpoint["last_raw_object_key"]
        + "|"
        + checkpoint["last_raw_object_sha256"]
    )

    digest = hashlib.sha256(
        seed.encode("utf-8")
    ).hexdigest()

    batch_id = f"incremental-{digest}"

    object_key = (
        f"raw/postgres/{entity}/"
        f"batch_id={batch_id}/"
        f"{entity}.parquet"
    )

    return batch_id, object_key


def find_pending_object(object_key):
    """Check whether a pending raw batch exists."""

    try:
        return get_object_metadata(object_key)

    except ClientError as exc:

        code = exc.response["Error"]["Code"]

        if code in {"404", "NoSuchKey", "NotFound"}:
            return None

        raise


def recover_pending_batch(
    entity,
    checkpoint,
    etag,
    dry_run=True,
):
    """Validate and recover an uploaded pending batch."""

    batch_id, object_key = get_next_batch_identity(
        entity,
        checkpoint,
    )

    metadata = find_pending_object(object_key)

    if metadata is None:
        return None

    raw_data = download_object_bytes(object_key)
    table = read_parquet_bytes(raw_data)

    if table.num_rows == 0:
        raise RuntimeError("Pending batch is empty.")

    if metadata["ContentLength"] != len(raw_data):
        raise RuntimeError("Pending batch size mismatch.")

    if metadata.get("ServerSideEncryption") != "AES256":
        raise RuntimeError("Pending batch encryption mismatch.")

    records = table.to_pylist()

    timestamps = {
        record["_ingested_at"]
        for record in records
    }

    if len(timestamps) != 1 or None in timestamps:
        raise RuntimeError("Invalid pending batch timestamps.")

    ingested_at = next(iter(timestamps))

    for record in records:

        if (
            record["_batch_id"] != batch_id
            or record["_source_system"] != "postgres"
            or record["_source_entity"] != entity
            or record["_source_file"] is not None
        ):
            raise RuntimeError("Pending batch metadata mismatch.")

    source_records = [
        {
            name: record[name]
            for name in POSTGRES_SCHEMAS[entity].names
        }
        for record in records
    ]

    business_key = POSTGRES_BUSINESS_KEYS[entity]

    identifiers = [
        record[business_key]
        for record in source_records
    ]

    if (
        None in identifiers
        or len(set(identifiers)) != len(identifiers)
    ):
        raise RuntimeError("Invalid pending batch business keys.")

    expected_table = build_postgres_arrow_table(
        records=source_records,
        table_name=entity,
        batch_id=batch_id,
        ingested_at=ingested_at,
    )

    if not table.equals(expected_table):
        raise RuntimeError("Pending batch validation failed.")

    updated_checkpoint = dict(checkpoint)

    updated_checkpoint.update({
        "last_raw_object_key": object_key,
        "last_raw_object_sha256": hashlib.sha256(
            raw_data
        ).hexdigest(),
        "last_batch_id": batch_id,
        "last_batch_row_count": table.num_rows,
        "checkpoint_updated_at": datetime.now(
            timezone.utc
        ).isoformat(),
    })

    if checkpoint["strategy"] == "watermark":

        column = checkpoint["watermark_column"]

        previous_watermark = datetime.fromisoformat(
            checkpoint["watermark_value"]
        )

        observed_watermark = max(
            record[column]
            for record in source_records
        )

        updated_checkpoint["watermark_value"] = max(
            previous_watermark,
            observed_watermark,
        ).isoformat()

    if dry_run:
        return {
            "status": "RECOVERY_PLANNED",
            "object_key": object_key,
            "recovered_rows": table.num_rows,
        }

    new_etag = write_checkpoint(
        source_system="postgres",
        entity=entity,
        checkpoint=updated_checkpoint,
        expected_etag=etag,
    )

    restored, restored_etag = read_checkpoint(
        "postgres",
        entity,
    )

    if (
        restored != updated_checkpoint
        or restored_etag != new_etag
    ):
        raise RuntimeError("Recovered checkpoint verification failed.")

    return {
        "status": "RECOVERED",
        "object_key": object_key,
        "recovered_rows": table.num_rows,
        "checkpoint": restored,
        "etag": restored_etag,
    }