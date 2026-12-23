"""Contracts use invented parcel IDs and catalog records, without a live connection."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from property_sources import PROPERTY_FIELDS, SOURCES, normalize_taxkey, read_resource, site_address


def catalog():
    return {
        "title": "Invented property source", "license_id": "cc-by", "metadata_modified": "2026-12-01",
        "resources": [{"id": SOURCES["mprop"]["resource_id"], "datastore_active": True,
                       "datastore_contains_all_records_of_source_file": True, "last_modified": "2026-12-01"}],
    }


class PropertySourceTests(unittest.TestCase):
    def test_taxkeys_preserve_zeroes_and_accept_grouped_input(self):
        self.assertEqual(normalize_taxkey(" 001-2345-678 "), "0012345678")
        for value in (1234567890, "123456789", "１２３４５６７８９０", "1e9", "001-23-45678"):
            with self.subTest(value=value), self.assertRaises(ValueError):
                normalize_taxkey(value)

    def test_address_preserves_range_suffix_and_missing_parts(self):
        row = {"HOUSE_NR_LO": "100", "HOUSE_NR_HI": "102", "HOUSE_NR_SFX": "A",
               "SDIR": "N", "STREET": "EXAMPLE", "STTYPE": "ST"}
        self.assertEqual(site_address(row), "100-102 A N EXAMPLE ST")
        row["HOUSE_NR_HI"] = "100"
        self.assertEqual(site_address(row), "100 A N EXAMPLE ST")
        self.assertIsNone(site_address({}))

    def test_resource_retains_provenance_and_requests_no_owner_fields(self):
        result = read_resource("mprop", lambda action, params: catalog())
        self.assertEqual(result["fields"], list(PROPERTY_FIELDS))
        self.assertEqual(result["coverage"], "City of Milwaukee only")
        self.assertFalse(any("OWNER" in field for field in result["fields"]))

    def test_changed_terms_or_incomplete_datastore_are_rejected(self):
        for change in ("license", "complete", "missing", "duplicate"):
            data = catalog()
            if change == "license":
                data["license_id"] = "other"
            elif change == "complete":
                data["resources"][0]["datastore_contains_all_records_of_source_file"] = False
            elif change == "missing":
                data["resources"] = []
            else:
                data["resources"] *= 2
            with self.subTest(change=change), self.assertRaises(ValueError):
                read_resource("mprop", lambda action, params: data)

    def test_newer_resources_keep_their_own_schema_and_reporting_year(self):
        for year in (2025,2026):
            name = f'sales_{year}'
            data = catalog()
            data['resources'][0].update(id=SOURCES[name]['resource_id'],name=str(year))
            result = read_resource(name,lambda action,params:data)
            self.assertEqual(result['sales_year'],year)
            self.assertIn('SoldasVacantFlag',result['fields'])
            self.assertNotIn('SoldAsVacantLand',result['fields'])
            data['resources'][0]['name'] = '2024'
            with self.assertRaises(ValueError):
                read_resource(name,lambda action,params:data)


if __name__ == "__main__":
    unittest.main()
