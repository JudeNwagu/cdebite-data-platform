"""Local tests for incremental persistence and recovery."""

import hashlib
import unittest

from contextlib import ExitStack
from datetime import datetime, timezone
from unittest.mock import patch

from extraction import ingest_postgres_incremental as ingestion
from extraction import postgres_recovery as recovery
from extraction import postgres_state as state

from extraction.parquet_utils import (
    build_postgres_arrow_table,
    table_to_parquet_bytes,
)


class TestIncrementalRecovery(unittest.TestCase):

    def setUp(self):

        self.entity = "couriers"

        self.timestamp = datetime(
            2026, 12, 13,
            tzinfo=timezone.utc,
        )

        self.first_record = {
            "courier_id":
                "00000000-0000-0000-0000-000000000001",
            "full_name": "Synthetic Courier One",
            "phone_number": None,
            "city": "Lisbon",
            "vehicle_type": "bicycle",
            "created_at": self.timestamp,
        }

        self.updated_record = {
            **self.first_record,
            "city": "Porto",
        }

        self.new_record = {
            **self.first_record,
            "courier_id":
                "00000000-0000-0000-0000-000000000002",
            "full_name": "Synthetic Courier Two",
        }

        self.initial_key = (
            "raw/postgres/couriers/"
            "batch_id=initial-load-001/"
            "couriers.parquet"
        )

        initial_table = build_postgres_arrow_table(
            records=[self.first_record],
            table_name=self.entity,
            batch_id="initial-load-001",
            ingested_at=self.timestamp,
        )

        initial_data = table_to_parquet_bytes(
            initial_table
        )

        # Simulated S3 storage in local memory.

        self.objects = {
            self.initial_key: initial_data
        }

        self.checkpoint = {
            "schema_version": 1,
            "source_system": "postgres",
            "entity": self.entity,
            "strategy": "snapshot_comparison",
            "business_key": "courier_id",
            "watermark_column": None,
            "watermark_value": None,
            "last_raw_object_key": self.initial_key,
            "last_raw_object_sha256": hashlib.sha256(
                initial_data
            ).hexdigest(),
            "last_batch_id": "initial-load-001",
            "last_batch_row_count": 1,
            "checkpoint_updated_at":
                self.timestamp.isoformat(),
        }

        self.etag = "etag-1"
        self.upload_count = 0
        self.checkpoint_write_count = 0
        self.fail_checkpoint_write = False

        self.current_records = [
            self.updated_record,
            self.new_record,
        ]

        # Replace external I/O with local test functions.

        self.stack = ExitStack()
        self.addCleanup(self.stack.close)

        replacements = [
            (
                ingestion,
                "read_checkpoint",
                self.fake_read_checkpoint,
            ),
            (
                recovery,
                "read_checkpoint",
                self.fake_read_checkpoint,
            ),
            (
                recovery,
                "write_checkpoint",
                self.fake_write_checkpoint,
            ),
            (
                ingestion,
                "download_object_bytes",
                self.fake_download,
            ),
            (
                recovery,
                "download_object_bytes",
                self.fake_download,
            ),
            (
                state,
                "download_object_bytes",
                self.fake_download,
            ),
            (
                ingestion,
                "get_object_metadata",
                self.fake_metadata,
            ),
            (
                recovery,
                "find_pending_object",
                self.fake_find_pending,
            ),
            (
                ingestion,
                "upload_parquet_bytes",
                self.fake_upload,
            ),
            (
                state,
                "discover_postgres_objects",
                self.fake_discover,
            ),
            (
                ingestion,
                "extract_snapshot_records",
                self.fake_extract,
            ),
        ]

        for module, name, replacement in replacements:

            self.stack.enter_context(
                patch.object(
                    module,
                    name,
                    side_effect=replacement,
                )
            )

    def fake_read_checkpoint(
        self,
        source_system,
        entity,
    ):

        return dict(self.checkpoint), self.etag

    def fake_write_checkpoint(
        self,
        source_system,
        entity,
        checkpoint,
        expected_etag=None,
    ):

        if self.fail_checkpoint_write:
            raise RuntimeError(
                "Simulated checkpoint write failure"
            )

        if expected_etag != self.etag:
            raise RuntimeError(
                "Simulated checkpoint conflict"
            )

        self.checkpoint_write_count += 1

        self.checkpoint = dict(checkpoint)

        self.etag = (
            f"etag-{self.checkpoint_write_count + 1}"
        )

        return self.etag

    def fake_download(self, object_key):

        return self.objects[object_key]

    def fake_metadata(self, object_key):

        return {
            "ContentLength": len(
                self.objects[object_key]
            ),
            "ServerSideEncryption": "AES256",
        }

    def fake_find_pending(self, object_key):

        if object_key not in self.objects:
            return None

        return self.fake_metadata(object_key)

    def fake_upload(
        self,
        parquet_data,
        object_key,
    ):

        if object_key in self.objects:
            raise RuntimeError(
                "Unexpected duplicate upload"
            )

        self.objects[object_key] = parquet_data

        self.upload_count += 1

        return f"s3://synthetic-test/{object_key}"

    def fake_discover(self, entity):

        return sorted(self.objects)

    def fake_extract(self, entity):

        return {
            "records": self.current_records,
            "row_count": len(self.current_records),
        }

    def test_dry_run_does_not_write(self):

        result = ingestion.ingest_incremental_entity(
            self.entity,
            dry_run=True,
        )

        self.assertEqual(
            result["status"],
            "CHANGES_PLANNED",
        )

        self.assertEqual(result["inserted"], 1)
        self.assertEqual(result["updated"], 1)
        self.assertEqual(self.upload_count, 0)
        self.assertEqual(
            self.checkpoint_write_count, 0
        )

    def test_persist_changes_and_retry(self):

        result = ingestion.ingest_incremental_entity(
            self.entity,
            dry_run=False,
        )

        self.assertEqual(result["status"], "SUCCESS")
        self.assertEqual(result["inserted"], 1)
        self.assertEqual(result["updated"], 1)
        self.assertEqual(result["rows_written"], 2)
        self.assertEqual(self.upload_count, 1)

        self.assertEqual(
            self.checkpoint_write_count, 1
        )

        self.assertEqual(
            self.checkpoint["last_batch_row_count"],
            2,
        )

        retry = ingestion.ingest_incremental_entity(
            self.entity,
            dry_run=False,
        )

        self.assertEqual(
            retry["status"],
            "NO_CHANGES",
        )

        self.assertEqual(self.upload_count, 1)

        self.assertEqual(
            self.checkpoint_write_count, 1
        )

    def test_recover_after_checkpoint_failure(self):

        self.fail_checkpoint_write = True

        with self.assertRaisesRegex(
            RuntimeError,
            "Simulated checkpoint write failure",
        ):

            ingestion.ingest_incremental_entity(
                self.entity,
                dry_run=False,
            )

        # Raw data exists, but checkpoint is unchanged.

        self.assertEqual(self.upload_count, 1)
        self.assertEqual(len(self.objects), 2)

        self.assertEqual(
            self.checkpoint["last_raw_object_key"],
            self.initial_key,
        )

        self.assertEqual(
            self.checkpoint_write_count, 0
        )

        # Dry run must identify recovery without writing.

        planned = ingestion.ingest_incremental_entity(
            self.entity,
            dry_run=True,
        )

        self.assertEqual(
            planned["status"],
            "RECOVERY_PLANNED",
        )

        self.assertEqual(
            planned["recovered_rows"], 2
        )

        self.assertEqual(
            self.checkpoint_write_count, 0
        )

        # Remove the simulated failure and retry.

        self.fail_checkpoint_write = False

        result = ingestion.ingest_incremental_entity(
            self.entity,
            dry_run=False,
        )

        self.assertEqual(
            result["status"],
            "RECOVERED_NO_CHANGES",
        )

        self.assertEqual(
            result["recovered_rows"], 2
        )

        self.assertEqual(
            result["batches_recovered"], 1
        )

        self.assertEqual(result["rows_written"], 0)
        self.assertEqual(self.upload_count, 1)

        self.assertEqual(
            self.checkpoint_write_count, 1
        )

        self.assertNotEqual(
            self.checkpoint["last_raw_object_key"],
            self.initial_key,
        )

        # A further retry must remain idempotent.

        retry = ingestion.ingest_incremental_entity(
            self.entity,
            dry_run=False,
        )

        self.assertEqual(
            retry["status"],
            "NO_CHANGES",
        )

        self.assertEqual(self.upload_count, 1)

        self.assertEqual(
            self.checkpoint_write_count, 1
        )

    def test_checkpoint_checksum_mismatch(self):

        self.checkpoint["last_raw_object_sha256"] = (
            "invalid-checksum"
        )

        with self.assertRaisesRegex(
            RuntimeError,
            "Checkpoint raw checksum mismatch",
        ):

            ingestion.ingest_incremental_entity(
                self.entity,
                dry_run=False,
            )

        self.assertEqual(self.upload_count, 0)

        self.assertEqual(
            self.checkpoint_write_count, 0
        )


if __name__ == "__main__":
    unittest.main()