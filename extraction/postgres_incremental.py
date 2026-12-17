"""Read-only incremental PostgreSQL extraction utilities."""

from datetime import datetime, timedelta, timezone

from psycopg import sql
from psycopg.rows import dict_row

from extraction.config import POSTGRES_SCHEMA
from extraction.postgres import (
    ALLOWED_TABLES,
    get_postgres_connection,
)
from extraction.schemas import POSTGRES_BUSINESS_KEYS

WATERMARK_ENTITIES = {
    "restaurants",
    "users",
    "orders",
    "payments",
}

SNAPSHOT_ENTITIES = {
    "couriers",
    "order_items",
}

DEFAULT_OVERLAP_HOURS = 24

def extract_incremental_records(
    entity: str,
    watermark: datetime,
    overlap_hours: int = DEFAULT_OVERLAP_HOURS,
) -> dict:
    """Extract records within a bounded watermark window."""

    if entity not in WATERMARK_ENTITIES:
        raise ValueError(
            f"Unsupported watermark entity: {entity}"
        )

    if watermark.utcoffset() is None:
        raise ValueError(
            "Watermark must be timezone-aware."
        )

    if overlap_hours < 0:
        raise ValueError(
            "Overlap hours must not be negative."
        )

    watermark = watermark.astimezone(timezone.utc)

    lower_bound = watermark - timedelta(
        hours=overlap_hours
    )

    business_key = POSTGRES_BUSINESS_KEYS[entity]

    query = sql.SQL(
        """
        SELECT *
        FROM {}.{}
        WHERE updated_at >= %s
          AND updated_at <= %s
        ORDER BY updated_at, {}
        """
    ).format(
        sql.Identifier(POSTGRES_SCHEMA),
        sql.Identifier(entity),
        sql.Identifier(business_key),
    )

    with get_postgres_connection() as connection:

        connection.read_only = True

        with connection.cursor(
            row_factory=dict_row
        ) as cursor:

            cursor.execute(
                "SELECT CURRENT_TIMESTAMP AS upper_bound"
            )

            upper_bound = cursor.fetchone()[
                "upper_bound"
            ].astimezone(timezone.utc)

            if upper_bound < watermark:
                raise RuntimeError(
                    "Source clock is behind the checkpoint."
                )

            cursor.execute(
                query,
                (lower_bound, upper_bound),
            )

            records = cursor.fetchall()

    return {
        "entity": entity,
        "strategy": "watermark",
        "previous_watermark": watermark,
        "lower_bound": lower_bound,
        "upper_bound": upper_bound,
        "records": records,
        "row_count": len(records),
    }

def extract_snapshot_records(entity: str) -> dict:
    """Extract a complete snapshot in stable key order."""

    if entity not in SNAPSHOT_ENTITIES:
        raise ValueError(
            f"Unsupported snapshot entity: {entity}"
        )

    if entity not in ALLOWED_TABLES:
        raise ValueError(
            f"Unsupported PostgreSQL table: {entity}"
        )

    business_key = POSTGRES_BUSINESS_KEYS[entity]

    query = sql.SQL(
        """
        SELECT *
        FROM {}.{}
        ORDER BY {}
        """
    ).format(
        sql.Identifier(POSTGRES_SCHEMA),
        sql.Identifier(entity),
        sql.Identifier(business_key),
    )

    with get_postgres_connection() as connection:

        connection.read_only = True

        with connection.cursor(
            row_factory=dict_row
        ) as cursor:

            cursor.execute(
                "SELECT CURRENT_TIMESTAMP AS observed_at"
            )

            observed_at = cursor.fetchone()[
                "observed_at"
            ].astimezone(timezone.utc)

            cursor.execute(query)

            records = cursor.fetchall()

    return {
        "entity": entity,
        "strategy": "snapshot_comparison",
        "observed_at": observed_at,
        "records": records,
        "row_count": len(records),
    }