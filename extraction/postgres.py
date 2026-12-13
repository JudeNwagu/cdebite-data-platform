"""Reusable PostgreSQL connection and extraction utilities."""

import psycopg

from psycopg import sql
from psycopg.rows import dict_row

from extraction.aws_ssm import get_postgres_credentials
from extraction.config import (
    POSTGRES_CONNECT_TIMEOUT,
    POSTGRES_PORT,
    POSTGRES_SCHEMA,
)


# Approved PostgreSQL source tables
ALLOWED_TABLES = {
    "users",
    "restaurants",
    "orders",
    "order_items",
    "payments",
    "couriers",
}


def get_postgres_connection() -> psycopg.Connection:
    """Establish an encrypted connection to PostgreSQL."""

    credentials = get_postgres_credentials()

    return psycopg.connect(
        host=credentials["host"],
        dbname=credentials["database_name"],
        user=credentials["username"],
        password=credentials["password"],
        port=POSTGRES_PORT,
        sslmode="require",
        connect_timeout=POSTGRES_CONNECT_TIMEOUT,
    )


def extract_table(table_name: str) -> list[dict]:
    """Extract all records from an approved PostgreSQL table."""

    if table_name not in ALLOWED_TABLES:
        raise ValueError(
            f"Unsupported source table: {table_name}"
        )

    query = sql.SQL("SELECT * FROM {}.{}").format(
        sql.Identifier(POSTGRES_SCHEMA),
        sql.Identifier(table_name),
    )

    with get_postgres_connection() as connection:

        connection.read_only = True

        with connection.cursor(row_factory=dict_row) as cursor:

            cursor.execute(query)

            records = cursor.fetchall()

    return records