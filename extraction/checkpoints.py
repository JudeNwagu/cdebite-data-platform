"""Persistent extraction checkpoints stored in Amazon S3."""

import json
import re

import boto3

from botocore.exceptions import ClientError

from extraction.config import AWS_REGION, RAW_DATA_BUCKET


CHECKPOINT_PREFIX = "_control/checkpoints"


class CheckpointConflictError(RuntimeError):
    """Raised when a conditional checkpoint write fails."""


def get_s3_client():
    """Create an S3 client using the configured AWS region."""

    return boto3.client(
        "s3",
        region_name=AWS_REGION,
    )


def checkpoint_key(
    source_system: str,
    entity: str,
) -> str:
    """Build a safe checkpoint object key."""

    for value in (source_system, entity):
        if not re.fullmatch(r"[a-z0-9_]+", value):
            raise ValueError(
                f"Invalid checkpoint identifier: {value}"
            )

    return (
        f"{CHECKPOINT_PREFIX}/"
        f"{source_system}/{entity}.json"
    )


def read_checkpoint(
    source_system: str,
    entity: str,
) -> tuple[dict | None, str | None]:
    """Read a checkpoint and its current S3 ETag."""

    key = checkpoint_key(source_system, entity)
    client = get_s3_client()

    try:
        response = client.get_object(
            Bucket=RAW_DATA_BUCKET,
            Key=key,
        )

    except ClientError as exc:
        code = exc.response["Error"]["Code"]

        if code in {"NoSuchKey", "404"}:
            return None, None

        raise

    body = response["Body"]

    try:
        checkpoint = json.loads(
            body.read().decode("utf-8")
        )
    finally:
        body.close()

    if not isinstance(checkpoint, dict):
        raise ValueError("Invalid checkpoint structure.")

    if checkpoint.get("source_system") != source_system:
        raise ValueError("Checkpoint source mismatch.")

    if checkpoint.get("entity") != entity:
        raise ValueError("Checkpoint entity mismatch.")

    if checkpoint.get("schema_version") != 1:
        raise ValueError("Unsupported checkpoint version.")

    return checkpoint, response["ETag"]


def write_checkpoint(
    source_system: str,
    entity: str,
    checkpoint: dict,
    expected_etag: str | None = None,
) -> str:
    """Create or conditionally update a checkpoint."""

    key = checkpoint_key(source_system, entity)

    if checkpoint.get("source_system") != source_system:
        raise ValueError("Checkpoint source mismatch.")

    if checkpoint.get("entity") != entity:
        raise ValueError("Checkpoint entity mismatch.")

    if checkpoint.get("schema_version") != 1:
        raise ValueError("Unsupported checkpoint version.")

    payload = json.dumps(
        checkpoint,
        sort_keys=True,
        indent=2,
        allow_nan=False,
    ).encode("utf-8")

    client = get_s3_client()

    condition = (
        {"IfNoneMatch": "*"}
        if expected_etag is None
        else {"IfMatch": expected_etag}
    )

    try:
        response = client.put_object(
            Bucket=RAW_DATA_BUCKET,
            Key=key,
            Body=payload,
            ContentType="application/json",
            ServerSideEncryption="AES256",
            **condition,
        )

    except ClientError as exc:
        code = exc.response["Error"]["Code"]

        if code in {
            "PreconditionFailed",
            "ConditionalRequestConflict",
            "412",
            "409",
        }:
            raise CheckpointConflictError(
                f"Checkpoint conflict: {key}"
            ) from exc

        raise

    return response["ETag"]