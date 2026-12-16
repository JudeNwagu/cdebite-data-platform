"""Load raw S3 Parquet files into Snowflake."""

import hashlib
import re
from pathlib import Path
from tempfile import TemporaryDirectory

import pyarrow as pa
import pyarrow.parquet as pq

from extraction.s3_utils import download_object_bytes
from extraction.snowflake_connection import (
    get_snowflake_connection,
)
from extraction.snowflake_schemas import (
    get_raw_schema,
    safe_identifier,
)
from extraction.initialize_warehouse import (
    validate_raw_table,
)


STAGE = "CDEBITE_DB.RAW.CDEBITE_RAW_STAGE"

FILE_FORMAT = "CDEBITE_DB.RAW.CDEBITE_PARQUET_FORMAT"

MANIFEST = "CDEBITE_DB.CONTROL.FILE_LOAD_MANIFEST"


def load_parquet_file(entity: str, object_key: str) -> dict:
    """Load one Parquet object and record its successful load."""

    expected_schema = get_raw_schema(entity)

    table_name = (
        f"CDEBITE_DB.RAW.{safe_identifier(entity)}"
    )

    # Confirm that the object belongs to the requested entity.
    allowed_prefixes = (
        f"raw/postgres/{entity}/",
        f"raw/google_sheets/{entity}/",
        f"raw/{entity}/",
    )

    if (
        not object_key.startswith(allowed_prefixes)
        or not object_key.endswith(".parquet")
    ):
        raise ValueError("Invalid source object key.")

    parquet_data = download_object_bytes(object_key)

    checksum = hashlib.sha256(
        parquet_data
    ).hexdigest()

    parquet_file = pq.ParquetFile(
        pa.BufferReader(parquet_data)
    )

    actual_schema = parquet_file.schema_arrow

    if not actual_schema.equals(
        expected_schema,
        check_metadata=False,
    ):
        raise RuntimeError(
            f"Parquet schema mismatch for {entity}."
        )

    expected_rows = parquet_file.metadata.num_rows

    if expected_rows <= 0:
        raise RuntimeError("Parquet file contains no rows.")

    # Include both object identity and file content.
    object_hash = hashlib.sha256(
        object_key.encode("utf-8")
    ).hexdigest()

    filename = f"{object_hash}_{checksum}.parquet"

    stage_path = f"{entity}/{filename}"

    with get_snowflake_connection("ingest") as conn:

        with conn.cursor() as cursor:

            validate_raw_table(cursor, entity)

            cursor.execute(
                f"""
                SELECT
                    SOURCE_SHA256,
                    EXPECTED_ROWS,
                    LOADED_ROWS,
                    TARGET_TABLE
                FROM {MANIFEST}
                WHERE SOURCE_OBJECT_KEY = %s
                """,
                (object_key,),
            )

            existing = cursor.fetchall()

            if existing:

                if len(existing) != 1:
                    raise RuntimeError(
                        "Duplicate manifest entries detected."
                    )

                if existing[0] != (
                    checksum,
                    expected_rows,
                    expected_rows,
                    table_name,
                ):
                    raise RuntimeError(
                        "Existing manifest record mismatch."
                    )

                print(f"SKIPPED: {object_key}")

                return {
                    "entity": entity,
                    "status": "SKIPPED",
                    "rows_loaded": 0,
                    "expected_rows": expected_rows,
                }

            # Upload the existing Parquet bytes unchanged.
            with TemporaryDirectory() as temp_dir:

                local_path = Path(temp_dir) / filename

                local_path.write_bytes(parquet_data)

                local_uri = (
                    f"file://{local_path.as_posix()}"
                )

                escaped_uri = local_uri.replace("'", "''")

                cursor.execute(
                    f"""
                    PUT '{escaped_uri}'
                    @{STAGE}/{entity}/
                    AUTO_COMPRESS = FALSE
                    OVERWRITE = FALSE
                    """
                )

                upload_columns = [
                    column[0].lower()
                    for column in cursor.description
                ]

                upload_results = [
                    dict(zip(upload_columns, row))
                    for row in cursor.fetchall()
                ]

                if len(upload_results) != 1:
                    raise RuntimeError(
                        "Unexpected PUT result count."
                    )

                upload_status = upload_results[0]["status"]

                if upload_status not in {
                    "UPLOADED",
                    "SKIPPED",
                }:
                    raise RuntimeError(
                        f"PUT failed: {upload_status}"
                    )

                print("STAGE UPLOAD:", upload_status)

            # Keep COPY and manifest insertion atomic.
            cursor.execute("BEGIN")

            try:

                cursor.execute(
                    f"""
                    COPY INTO {table_name}
                    FROM @{STAGE}/{entity}/
                    FILES = ('{filename}')
                    FILE_FORMAT = (
                        FORMAT_NAME = '{FILE_FORMAT}'
                    )
                    MATCH_BY_COLUMN_NAME = CASE_INSENSITIVE
                    ON_ERROR = ABORT_STATEMENT
                    FORCE = FALSE
                    PURGE = FALSE
                    """
                )

                copy_query_id = cursor.sfqid

                copy_columns = [
                    column[0].lower()
                    for column in cursor.description
                ]

                copy_results = [
                    dict(zip(copy_columns, row))
                    for row in cursor.fetchall()
                ]

                if len(copy_results) != 1:
                    raise RuntimeError(
                        "Unexpected COPY result count."
                    )

                result = copy_results[0]

                loaded_rows = int(result["rows_loaded"])

                parsed_rows = int(result["rows_parsed"])

                errors_seen = int(result["errors_seen"])

                if (
                    result["status"] != "LOADED"
                    or loaded_rows != expected_rows
                    or parsed_rows != expected_rows
                    or errors_seen != 0
                ):
                    raise RuntimeError(
                        f"COPY validation failed: {result}"
                    )

                cursor.execute(
                    f"""
                    INSERT INTO {MANIFEST} (
                        SOURCE_OBJECT_KEY,
                        SOURCE_SHA256,
                        SOURCE_ENTITY,
                        TARGET_TABLE,
                        STAGE_FILE_PATH,
                        EXPECTED_ROWS,
                        LOADED_ROWS,
                        COPY_QUERY_ID
                    )
                    VALUES (
                        %s, %s, %s, %s,
                        %s, %s, %s, %s
                    )
                    """,
                    (
                        object_key,
                        checksum,
                        entity,
                        table_name,
                        stage_path,
                        expected_rows,
                        loaded_rows,
                        copy_query_id,
                    ),
                )

                conn.commit()

            except Exception:
                conn.rollback()
                raise

    print("ENTITY:", entity)
    print("EXPECTED ROWS:", expected_rows)
    print("LOADED ROWS:", loaded_rows)
    print("COPY QUERY ID:", copy_query_id)
    print("LOAD STATUS: SUCCESS")

    return {
        "entity": entity,
        "status": "LOADED",
        "rows_loaded": loaded_rows,
        "expected_rows": expected_rows,
    }