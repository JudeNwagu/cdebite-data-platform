"""Read partitioned Parquet datasets from the source S3 bucket."""

from datetime import date

import boto3

from extraction.config import (
    AWS_REGION,
    SOURCE_DATA_BUCKET,
    SOURCE_DATA_PREFIX,
)


S3_SOURCE_ENTITIES = (
    "app_events",
    "driver_gps_pings",
)


def list_source_objects(entity: str) -> list[str]:
    """Discover all Parquet object keys for a source entity."""

    if entity not in S3_SOURCE_ENTITIES:
        raise ValueError(f"Unsupported source entity: {entity}")

    s3 = boto3.client("s3", region_name=AWS_REGION)

    prefix = f"{SOURCE_DATA_PREFIX}{entity}/"

    paginator = s3.get_paginator("list_objects_v2")

    object_keys = []

    for page in paginator.paginate(
        Bucket=SOURCE_DATA_BUCKET,
        Prefix=prefix,
    ):
        for item in page.get("Contents", []):
            key = item["Key"]

            if key.endswith(".parquet"):
                object_keys.append(key)

    return sorted(object_keys)


def download_source_object(object_key: str) -> bytes:
    """Download a Parquet object from the source bucket."""

    if not object_key.startswith(SOURCE_DATA_PREFIX):
        raise ValueError("Invalid source object prefix.")

    s3 = boto3.client("s3", region_name=AWS_REGION)

    response = s3.get_object(
        Bucket=SOURCE_DATA_BUCKET,
        Key=object_key,
    )

    body = response["Body"]

    try:
        return body.read()
    finally:
        body.close()


def parse_source_key(
    object_key: str,
    entity: str,
) -> tuple[date, str]:
    """Extract the partition date and filename from a source key."""

    prefix = f"{SOURCE_DATA_PREFIX}{entity}/"

    if not object_key.startswith(prefix):
        raise ValueError("Object key does not match source entity.")

    relative_key = object_key.removeprefix(prefix)
    parts = relative_key.split("/")

    if len(parts) != 4:
        raise ValueError(
            f"Unexpected partition structure: {object_key}"
        )

    year_part, month_part, day_part, filename = parts

    if not (
        year_part.startswith("year=")
        and month_part.startswith("month=")
        and day_part.startswith("day=")
        and filename.endswith(".parquet")
    ):
        raise ValueError(
            f"Invalid partition structure: {object_key}"
        )

    partition_date = date(
        int(year_part.removeprefix("year=")),
        int(month_part.removeprefix("month=")),
        int(day_part.removeprefix("day=")),
    )

    return partition_date, filename
