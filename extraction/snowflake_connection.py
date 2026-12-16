"""Restricted Snowflake service connections."""

import os
from pathlib import Path

import snowflake.connector

from extraction.config import PROJECT_ROOT


def get_snowflake_connection(identity: str = "ingest"):
    """Connect using a dedicated pipeline service identity."""

    identities = {
        "ingest": "RAW",
        "transform": "STAGING",
    }

    if identity not in identities:
        raise ValueError(f"Unsupported service identity: {identity}")

    prefix = f"SNOWFLAKE_{identity.upper()}"

    key_path = os.getenv(f"{prefix}_PRIVATE_KEY_PATH")
    passphrase = os.getenv(f"{prefix}_PRIVATE_KEY_PASSPHRASE")

    if not key_path or not passphrase:
        raise ValueError(
            f"Missing Snowflake credentials for {identity}."
        )

    private_key_path = Path(key_path).expanduser()

    if not private_key_path.is_absolute():
        private_key_path = PROJECT_ROOT / private_key_path

    if not private_key_path.is_file():
        raise FileNotFoundError(
            "Snowflake private key file not found."
        )

    connection = snowflake.connector.connect(
        account=os.getenv(
            "SNOWFLAKE_ACCOUNT",
            "EZYNCGR-LS89610",
        ),
        user=f"CDEBITE_{identity.upper()}_SVC",
        role=f"CDEBITE_{identity.upper()}_ROLE",
        warehouse="CDEBITE_WH",
        database="CDEBITE_DB",
        schema=identities[identity],
        authenticator="SNOWFLAKE_JWT",
        private_key_file=str(private_key_path),
        private_key_password=passphrase,
        login_timeout=30,
        enable_server_session_keep_alive_auto_detection=False,
    )

    try:
        with connection.cursor() as cursor:
            cursor.execute("USE SECONDARY ROLES NONE")
            cursor.execute("ALTER SESSION SET TIMEZONE = 'UTC'")
    except Exception:
        connection.close()
        raise

    return connection