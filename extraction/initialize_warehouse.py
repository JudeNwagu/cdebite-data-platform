"""Initialize Snowflake RAW tables and loading controls."""

from extraction.snowflake_connection import (
    get_snowflake_connection,
)
from extraction.snowflake_schemas import (
    SOURCE_SCHEMAS,
    arrow_to_snowflake,
    build_create_table_sql,
    get_raw_schema,
)


MANIFEST_SQL = """
CREATE TABLE IF NOT EXISTS
CDEBITE_DB.CONTROL.FILE_LOAD_MANIFEST (
    SOURCE_OBJECT_KEY VARCHAR NOT NULL,
    SOURCE_SHA256 VARCHAR(64) NOT NULL,
    SOURCE_ENTITY VARCHAR NOT NULL,
    TARGET_TABLE VARCHAR NOT NULL,
    STAGE_FILE_PATH VARCHAR NOT NULL,
    EXPECTED_ROWS NUMBER(38,0) NOT NULL,
    LOADED_ROWS NUMBER(38,0) NOT NULL,
    COPY_QUERY_ID VARCHAR NOT NULL,
    LOADED_AT TIMESTAMP_LTZ(6)
        NOT NULL DEFAULT CURRENT_TIMESTAMP(6),

    PRIMARY KEY (SOURCE_OBJECT_KEY, SOURCE_SHA256)
);
"""


def normalize_type(sql_type: str) -> str:
    """Normalize equivalent Snowflake type names."""

    sql_type = sql_type.upper().replace(" ", "")

    if sql_type.startswith("VARCHAR"):
        return "VARCHAR"

    if sql_type in {"FLOAT", "DOUBLE", "DOUBLEPRECISION"}:
        return "FLOAT"

    return sql_type


def validate_raw_table(cursor, entity: str) -> None:
    """Verify actual columns against the Arrow data contract."""

    table_name = entity.upper()

    cursor.execute(
        f"DESC TABLE CDEBITE_DB.RAW.{table_name}"
    )

    actual = [
        (
            row[0],
            normalize_type(row[1]),
            row[3],
        )
        for row in cursor.fetchall()
    ]

    expected = [
        (
            field.name.upper(),
            normalize_type(
                arrow_to_snowflake(field.type)
            ),
            "Y" if field.nullable else "N",
        )
        for field in get_raw_schema(entity)
    ]

    if actual != expected:
        raise RuntimeError(
            f"Schema mismatch for {table_name}.\n"
            f"Expected: {expected}\n"
            f"Actual: {actual}"
        )

    print(
        f"{table_name}: "
        f"{len(actual)} columns verified"
    )


def initialize_warehouse() -> None:
    """Create and validate warehouse loading tables."""

    with get_snowflake_connection("ingest") as conn:

        with conn.cursor() as cursor:

            for entity in sorted(SOURCE_SCHEMAS):

                cursor.execute(
                    build_create_table_sql(entity)
                )

                validate_raw_table(cursor, entity)

            cursor.execute(MANIFEST_SQL)

            cursor.execute("""
                SELECT COUNT(*)
                FROM CDEBITE_DB.CONTROL.FILE_LOAD_MANIFEST
            """)

            manifest_count = cursor.fetchone()[0]

            print("\nRAW TABLES VERIFIED:", len(SOURCE_SCHEMAS))
            print("MANIFEST RECORDS:", manifest_count)

    print("\nWAREHOUSE INITIALIZATION COMPLETE")


if __name__ == "__main__":
    initialize_warehouse()