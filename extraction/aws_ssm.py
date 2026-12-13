"""Retrieve PostgreSQL credentials from AWS Parameter Store."""

import json

import boto3

from extraction.config import AWS_REGION, POSTGRES_SSM_PARAMETER


def get_postgres_credentials() -> dict[str, str]:
    """Retrieve and validate PostgreSQL credentials from SSM."""

    ssm = boto3.client(
        "ssm",
        region_name=AWS_REGION,
    )

    response = ssm.get_parameter(
        Name=POSTGRES_SSM_PARAMETER,
        WithDecryption=True,
    )

    credentials = json.loads(response["Parameter"]["Value"])

    required_fields = {
        "host",
        "database_name",
        "username",
        "password",
    }

    if not isinstance(credentials, dict):
        raise ValueError("PostgreSQL credentials must be a JSON object.")

    if not all(
        isinstance(credentials.get(field), str)
        and credentials[field].strip()
        for field in required_fields
    ):
        raise ValueError(
            "PostgreSQL credentials contain missing or invalid fields."
        )

    return {
        field: credentials[field]
        for field in required_fields
    }