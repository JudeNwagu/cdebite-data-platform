"""Execute pipeline commands with securely prepared Snowflake keys."""

import argparse
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path


def main() -> int:
    """Prepare a restricted private key and execute a pipeline command."""

    parser = argparse.ArgumentParser(
        description="Run a command with secure Snowflake authentication."
    )

    parser.add_argument(
        "identity",
        choices=["ingest", "transform"],
    )

    parser.add_argument(
        "command",
        nargs=argparse.REMAINDER,
    )

    args = parser.parse_args()

    command = args.command

    if command and command[0] == "--":
        command = command[1:]

    if not command:
        parser.error("A pipeline command is required.")

    prefix = f"SNOWFLAKE_{args.identity.upper()}"

    key_variable = f"{prefix}_PRIVATE_KEY_PATH"
    passphrase_variable = f"{prefix}_PRIVATE_KEY_PASSPHRASE"

    source_path = os.getenv(key_variable)
    passphrase = os.getenv(passphrase_variable)

    if not source_path or not passphrase:
        raise ValueError(
            f"Missing runtime credentials for {args.identity}."
        )

    source = Path(source_path)

    if not source.is_file():
        raise FileNotFoundError("Private key file not found.")

    environment = os.environ.copy()

    with tempfile.TemporaryDirectory(
        prefix="cdebite-key-"
    ) as directory:

        target = Path(directory) / f"{args.identity}.p8"

        shutil.copyfile(source, target)
        target.chmod(0o600)

        if target.stat().st_mode & 0o777 != 0o600:
            raise PermissionError(
                "Private key permissions could not be secured."
            )

        environment[key_variable] = str(target)

        if args.identity == "transform":
            environment[
                "DBT_ENV_SECRET_SNOWFLAKE_TRANSFORM_PRIVATE_KEY_PASSPHRASE"
            ] = passphrase

        print(
            f"Secure runtime prepared for {args.identity}.",
            flush=True,
        )

        result = subprocess.run(
            command,
            env=environment,
            check=False,
        )

        return result.returncode


if __name__ == "__main__":
    sys.exit(main())