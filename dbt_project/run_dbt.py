"""Run local dbt commands using secure Snowflake authentication."""

import os
import subprocess
import sys
from getpass import getpass
from pathlib import Path


def main() -> int:
    """Execute a dbt command using the CDEBite project profile."""

    if len(sys.argv) < 2:
        print("Usage: python dbt_project/run_dbt.py <dbt command>")
        return 1

    project_dir = Path(__file__).resolve().parent

    private_key_path = (
        Path.home()
        / ".cdebite-secrets"
        / "snowflake_transform_private_key.p8"
    )

    if not private_key_path.is_file():
        raise FileNotFoundError(
            f"Transformation private key not found: {private_key_path}"
        )

    environment = os.environ.copy()

    environment["SNOWFLAKE_TRANSFORM_PRIVATE_KEY_PATH"] = str(
        private_key_path
    )

    secret_name = (
        "DBT_ENV_SECRET_SNOWFLAKE_TRANSFORM_PRIVATE_KEY_PASSPHRASE"
    )

    environment[secret_name] = getpass(
        "Enter transformation private key passphrase: "
    )

    try:
        result = subprocess.run(
            [
                "dbt",
                *sys.argv[1:],
                "--project-dir",
                str(project_dir),
                "--profiles-dir",
                str(project_dir),
            ],
            env=environment,
            check=False,
        )

        return result.returncode

    finally:
        environment.pop(secret_name, None)


if __name__ == "__main__":
    sys.exit(main())
