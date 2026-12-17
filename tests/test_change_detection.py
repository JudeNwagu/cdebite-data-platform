"""Automated tests for PostgreSQL record-level change detection."""

import unittest

from datetime import datetime, timezone

from extraction.change_detection import (
    detect_changes,
    normalize_records,
)


def make_courier(
    identifier: str,
    city: str = "Lisbon",
) -> dict:
    """Create a synthetic courier record."""

    return {
        "courier_id": identifier,
        "full_name": "Synthetic Test Courier",
        "phone_number": None,
        "city": city,
        "vehicle_type": "bicycle",
        "created_at": datetime(
            2026, 10, 1,
            tzinfo=timezone.utc,
        ),
    }


class TestChangeDetection(unittest.TestCase):
    """Verify incremental record comparison behaviour."""

    def setUp(self):

        self.first_id = (
            "00000000-0000-0000-0000-000000000001"
        )

        self.second_id = (
            "00000000-0000-0000-0000-000000000002"
        )

        self.third_id = (
            "00000000-0000-0000-0000-000000000003"
        )

        self.first_record = make_courier(
            self.first_id
        )

        self.second_record = make_courier(
            self.second_id
        )

        self.previous_table = normalize_records(
            "couriers",
            [
                self.first_record,
                self.second_record,
            ],
        )

    def test_unchanged_records(self):

        result = detect_changes(
            entity="couriers",
            current_records=[
                self.first_record,
                self.second_record,
            ],
            previous_table=self.previous_table,
            full_snapshot=True,
        )

        self.assertEqual(result["inserted_count"], 0)
        self.assertEqual(result["updated_count"], 0)
        self.assertEqual(result["unchanged_count"], 2)
        self.assertEqual(result["missing_count"], 0)

    def test_inserted_record(self):

        new_record = make_courier(
            self.third_id
        )

        result = detect_changes(
            entity="couriers",
            current_records=[
                self.first_record,
                self.second_record,
                new_record,
            ],
            previous_table=self.previous_table,
            full_snapshot=True,
        )

        self.assertEqual(result["inserted_count"], 1)
        self.assertEqual(result["updated_count"], 0)
        self.assertEqual(result["unchanged_count"], 2)

        self.assertEqual(
            result["inserted_records"][0]["courier_id"],
            self.third_id,
        )

    def test_updated_record(self):

        updated_record = make_courier(
            self.first_id,
            city="Porto",
        )

        result = detect_changes(
            entity="couriers",
            current_records=[
                updated_record,
                self.second_record,
            ],
            previous_table=self.previous_table,
            full_snapshot=True,
        )

        self.assertEqual(result["updated_count"], 1)
        self.assertEqual(result["inserted_count"], 0)
        self.assertEqual(result["unchanged_count"], 1)

        self.assertEqual(
            result["updated_records"][0]["city"],
            "Porto",
        )

    def test_missing_snapshot_record(self):

        result = detect_changes(
            entity="couriers",
            current_records=[self.first_record],
            previous_table=self.previous_table,
            full_snapshot=True,
        )

        self.assertEqual(result["missing_count"], 1)

        self.assertEqual(
            result["missing_business_keys"],
            [self.second_id],
        )

    def test_partial_extraction_not_deletion(self):

        result = detect_changes(
            entity="couriers",
            current_records=[self.first_record],
            previous_table=self.previous_table,
            full_snapshot=False,
        )

        self.assertEqual(result["missing_count"], 0)

    def test_empty_incremental_result(self):

        result = detect_changes(
            entity="couriers",
            current_records=[],
            previous_table=self.previous_table,
            full_snapshot=False,
        )

        self.assertEqual(result["inserted_count"], 0)
        self.assertEqual(result["updated_count"], 0)
        self.assertEqual(result["missing_count"], 0)
        self.assertEqual(result["changed_records"], [])

    def test_duplicate_business_key(self):

        with self.assertRaises(RuntimeError):

            detect_changes(
                entity="couriers",
                current_records=[
                    self.first_record,
                    self.first_record,
                ],
                previous_table=self.previous_table,
                full_snapshot=True,
            )


if __name__ == "__main__":
    unittest.main()