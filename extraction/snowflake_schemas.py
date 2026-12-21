"""Generate Snowflake RAW table definitions from Arrow schemas."""

import re

import pyarrow as pa

from extraction.schemas import (
    GOOGLE_SHEETS_SCHEMAS,
    INGESTION_METADATA_FIELDS,
    POSTGRES_SCHEMAS,
)

APP_EVENTS_SCHEMA = pa.schema([
    pa.field("event_id", pa.large_string()),
    pa.field("session_id", pa.large_string()),
    pa.field("user_id", pa.large_string()),
    pa.field("order_id", pa.large_string()),
    pa.field("restaurant_id", pa.large_string()),
    pa.field("event_name", pa.large_string()),
    pa.field("event_timestamp", pa.timestamp("us", tz="UTC")),
    pa.field("ingested_at", pa.timestamp("us", tz="UTC")),
    pa.field("promo_code", pa.large_string()),
    pa.field("device_platform", pa.large_string()),
    pa.field("app_version", pa.large_string()),
    pa.field("city", pa.large_string()),
    pa.field("event_properties", pa.large_string()),
])


DRIVER_GPS_PINGS_SCHEMA = pa.schema([
    pa.field("ping_id", pa.large_string()),
    pa.field("courier_id", pa.large_string()),
    pa.field("order_id", pa.large_string()),
    pa.field("ping_timestamp", pa.timestamp("us", tz="UTC")),
    pa.field("received_at", pa.timestamp("us", tz="UTC")),
    pa.field("latitude", pa.float64()),
    pa.field("longitude", pa.float64()),
    pa.field("speed_kmh", pa.float64()),
    pa.field("heading_deg", pa.float64()),
    pa.field("accuracy_m", pa.float64()),
    pa.field("courier_status", pa.large_string()),
    pa.field("battery_pct", pa.int64()),
])


SOURCE_SCHEMAS = {
    **POSTGRES_SCHEMAS,
    **GOOGLE_SHEETS_SCHEMAS,
    "app_events": APP_EVENTS_SCHEMA,
    "driver_gps_pings": DRIVER_GPS_PINGS_SCHEMA,
}


def get_raw_schema(entity: str) -> pa.Schema:
    """Return the source schema with ingestion metadata."""

    if entity not in SOURCE_SCHEMAS:
        raise ValueError(f"Unsupported entity: {entity}")

    return pa.schema([
        *SOURCE_SCHEMAS[entity],
        *INGESTION_METADATA_FIELDS,
    ])


def arrow_to_snowflake(data_type: pa.DataType) -> str:
    """Map supported Arrow types to Snowflake SQL types."""

    if (
        pa.types.is_string(data_type)
        or pa.types.is_large_string(data_type)
    ):
        return "VARCHAR"

    if pa.types.is_boolean(data_type):
        return "BOOLEAN"

    if pa.types.is_int32(data_type):
        return "NUMBER(10,0)"

    if pa.types.is_int64(data_type):
        return "NUMBER(19,0)"

    if pa.types.is_floating(data_type):
        return "FLOAT"

    if pa.types.is_decimal(data_type):
        return (
            f"NUMBER({data_type.precision},"
            f"{data_type.scale})"
        )

    if (
        pa.types.is_timestamp(data_type)
        and data_type.tz == "UTC"
        and data_type.unit == "us"
    ):
        return "TIMESTAMP_LTZ(6)"

    raise TypeError(
        f"Unsupported Arrow data type: {data_type}"
    )


def safe_identifier(name: str) -> str:
    """Validate a SQL identifier before constructing SQL."""

    if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", name):
        raise ValueError(f"Invalid SQL identifier: {name}")

    return name.upper()


def build_create_table_sql(entity: str) -> str:
    """Generate a non-destructive RAW table creation statement."""

    schema = get_raw_schema(entity)

    columns = []

    for field in schema:
        name = safe_identifier(field.name)
        sql_type = arrow_to_snowflake(field.type)

        nullable = "" if field.nullable else " NOT NULL"

        columns.append(
            f"    {name} {sql_type}{nullable}"
        )

    column_definitions = ",\n".join(columns)

    table_name = safe_identifier(entity)

    return (
        f"CREATE TABLE IF NOT EXISTS "
        f"CDEBITE_DB.RAW.{table_name} (\n"
        f"{column_definitions}\n"
        f");"
    )