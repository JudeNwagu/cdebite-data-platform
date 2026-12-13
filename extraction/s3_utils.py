"""Reusable AWS S3 storage utilities."""

import base64
import hashlib

import boto3

from botocore.exceptions import ClientError

from extraction.config import AWS_REGION, RAW_DATA_BUCKET


def download_object_bytes(object_key: str) -> bytes:
    """Download an object from the raw-data lake."""

    s3 = boto3.client("s3", region_name=AWS_REGION)

    response = s3.get_object(
        Bucket=RAW_DATA_BUCKET,
        Key=object_key,
    )

    body = response["Body"]

    try:
        return body.read()
    finally:
        body.close()


def upload_parquet_bytes(
    parquet_data: bytes,
    object_key: str,
) -> str:
    """Upload Parquet data without overwriting existing objects."""

    if not parquet_data:
        raise ValueError("Parquet data must not be empty.")

    if not object_key.startswith("raw/"):
        raise ValueError("Object key must begin with raw/.")

    if not object_key.endswith(".parquet"):
        raise ValueError("Object key must end with .parquet.")

    s3 = boto3.client("s3", region_name=AWS_REGION)

    checksum = base64.b64encode(
        hashlib.sha256(parquet_data).digest()
    ).decode("ascii")

    try:
        s3.put_object(
            Bucket=RAW_DATA_BUCKET,
            Key=object_key,
            Body=parquet_data,
            ContentType="application/vnd.apache.parquet",
            ServerSideEncryption="AES256",
            ChecksumSHA256=checksum,
            IfNoneMatch="*",
        )

    except ClientError as error:

        error_code = error.response["Error"]["Code"]

        if error_code not in {"PreconditionFailed", "412"}:
            raise

        existing_data = download_object_bytes(object_key)

        if existing_data != parquet_data:
            raise RuntimeError(
                "An object with different content already "
                "exists at this key."
            ) from None

    return f"s3://{RAW_DATA_BUCKET}/{object_key}"


def get_object_metadata(object_key: str) -> dict:
    """Retrieve metadata for a stored S3 object."""

    s3 = boto3.client("s3", region_name=AWS_REGION)

    return s3.head_object(
        Bucket=RAW_DATA_BUCKET,
        Key=object_key,
    )
