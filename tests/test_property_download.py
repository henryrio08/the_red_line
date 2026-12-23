"""Exercise acquisition failures using tiny, independent public-API fixtures."""

import csv
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from download_properties import download, load_snapshot
from property_sources import PROPERTY_FIELDS
from test_property_sources import catalog


def record(row_id, taxkey):
    row = dict.fromkeys(PROPERTY_FIELDS)
    row.update({"_id": row_id, "TAXKEY": taxkey, "YR_ASSMT": "2025", "HOUSE_NR_LO": "100"})
    return row


class FakeAPI:
    def __init__(self):
        self.rows = [record(1, "0012345678"), record(2, "0012345679"), record(3, "0012345680")]
        self.mode = None
        self.catalog_calls = 0

    def __call__(self, action, parameters):
        if action == "package_show":
            self.catalog_calls += 1
            result = catalog()
            if self.mode == "catalog_change" and self.catalog_calls > 1:
                result["resources"][0]["last_modified"] = "2026-12-02"
            return result
        offset, limit = parameters["offset"], parameters["limit"]
        rows = [dict(row) for row in self.rows[offset:offset + limit]]
        schema = [{"id": field, "type": "int" if field == "_id" else "text"} for field in PROPERTY_FIELDS]
        total = len(self.rows)
        if offset:
            if self.mode == "duplicate_id":
                rows[0]["_id"] = 1
            if self.mode == "short_page":
                rows = []
            if self.mode == "count_change":
                total += 1
        if self.mode == "schema_change":
            schema.pop()
        return {"records": rows, "fields": schema, "total": total,
                "total_was_estimated": self.mode == "estimated"}


class PropertyDownloadTests(unittest.TestCase):
    def test_complete_pages_provenance_cache_and_immutable_refresh(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            api = FakeAPI()
            path, metadata = download("mprop", root, fetch=api, page_size=2)
            self.assertEqual(metadata["row_count"], 3)
            self.assertEqual(metadata["assessment_year_counts"], {"2025": 3})
            self.assertEqual(metadata["missing_by_field"]["LOT_AREA"], 3)
            with path.open(newline="") as file:
                self.assertEqual(next(csv.DictReader(file))["TAXKEY"], "0012345678")
            def no_network(*args):
                self.fail("The cache should not contact the publisher")
            self.assertEqual(download("mprop", root, fetch=no_network)[0], path)
            newer, _ = download("mprop", root, refresh=True, fetch=FakeAPI(), page_size=2)
            self.assertNotEqual(newer, path)
            self.assertTrue(path.exists())
            self.assertEqual(load_snapshot("mprop", root)[0], newer)

    def test_incomplete_unstable_or_reordered_source_preserves_last_snapshot(self):
        for mode in ("duplicate_id", "short_page", "count_change", "schema_change", "estimated", "catalog_change"):
            with self.subTest(mode=mode), tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                prior, _ = download("mprop", root, fetch=FakeAPI(), page_size=2)
                pointer = (root / "mprop/latest.json").read_bytes()
                api = FakeAPI()
                api.mode = mode
                with self.assertRaises(ValueError):
                    download("mprop", root, refresh=True, fetch=api, page_size=2)
                self.assertEqual((root / "mprop/latest.json").read_bytes(), pointer)
                self.assertEqual(load_snapshot("mprop", root)[0], prior)

    def test_modified_csv_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            path, _ = download("mprop", root, fetch=FakeAPI(), page_size=2)
            path.write_text(path.read_text().replace("2025", "2099"))
            with self.assertRaises(ValueError):
                load_snapshot("mprop", root)

    def test_malformed_taxkey_is_not_silently_repaired(self):
        with tempfile.TemporaryDirectory() as directory:
            api = FakeAPI()
            api.rows[0]["TAXKEY"] = "123"
            with self.assertRaises(ValueError):
                download("mprop", Path(directory), fetch=api, page_size=2)
            self.assertFalse((Path(directory) / "mprop/latest.json").exists())


if __name__ == "__main__":
    unittest.main()
