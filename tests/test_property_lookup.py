"""Check lookup ambiguity, sale retention, and escaped report output using invented facts."""

import csv
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from hmda import file_sha256
from property_lookup import build_report, find_property, number_label, recorded_sales, search_properties
from property_sources import PROPERTY_FIELDS, SALES_FIELDS


def write_csv(path, fields, rows):
    with path.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def property_row(key="0012345678"):
    row = dict.fromkeys(PROPERTY_FIELDS, "")
    row.update({"_id": "1", "TAXKEY": key, "HOUSE_NR_LO": "100", "HOUSE_NR_HI": "102",
                "SDIR": "N", "STREET": "EXAMPLE", "STTYPE": "ST", "YR_ASSMT": "2025",
                "C_A_TOTAL": "200000", "BLDG_AREA": "1500", "YR_BUILT": "1920"})
    return row


def sale_row(row_id="1", date="01/02/2024"):
    row = dict.fromkeys(SALES_FIELDS, "")
    row.update({"_id": row_id, "PropertyID": "42", "taxkey": "0012345678", "Sale_date": date,
                "Sale_price": "150000", "PropType": "Residential", "Address": "100 N EXAMPLE ST"})
    return row


class PropertyLookupTests(unittest.TestCase):
    def test_address_search_keeps_ambiguous_parcels_and_full_count(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "properties.csv"
            write_csv(path, PROPERTY_FIELDS, [property_row(), property_row("0012345679")])
            matches, count = search_properties(path, "  n  example ", limit=1)
            self.assertEqual(count, 2)
            self.assertEqual(matches[0]["address"], "100-102 N EXAMPLE ST")
            self.assertEqual(len(matches), 1)
            self.assertEqual(find_property(path, "001-2345-678")["TAXKEY"], "0012345678")
            with self.assertRaises(ValueError):
                find_property(path, "9999999999")

    def test_duplicate_property_key_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "properties.csv"
            write_csv(path, PROPERTY_FIELDS, [property_row(), property_row()])
            with self.assertRaises(ValueError):
                find_property(path, "0012345678")

    def test_repeated_sales_are_retained_and_sorted_without_using_property_id_as_event_id(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "sales.csv"
            write_csv(path, SALES_FIELDS, [sale_row(), sale_row("2", "12/01/2024")])
            self.assertEqual([row["_id"] for row in recorded_sales(path, "0012345678")], ["2", "1"])
            write_csv(path, SALES_FIELDS, [sale_row("1", "01/01/2025")])
            with self.assertRaises(ValueError):
                recorded_sales(path, "0012345678")

    def test_number_labels_do_not_turn_missing_area_into_measured_zero(self):
        self.assertEqual(number_label(""), "Not recorded")
        self.assertEqual(number_label("0", zero_missing=True), "Not established (source: 0)")
        self.assertEqual(number_label("0"), "0")
        self.assertEqual(number_label("150000.25", money=True), "$150,000.25")
        for value in ("NaN", "Infinity", "-1", "unknown"):
            self.assertIn("Not established", number_label(value))

    def test_report_escapes_sources_preserves_year_and_records_exact_inputs(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            properties, sales = root / "properties.csv", root / "sales.csv"
            row = property_row()
            row["STREET"] = '<script>alert("x")</script>'
            write_csv(properties, PROPERTY_FIELDS, [row])
            write_csv(sales, SALES_FIELDS, [])
            def snapshot(name, unused):
                return (properties if name == "mprop" else sales), {
                    "snapshot_id": "invented-" + name, "resource_last_modified": "2026-12-01",
                    "retrieved_at_utc": "2026-12-23T10:00:00+00:00", "csv_sha256": file_sha256(properties if name == "mprop" else sales),
                }
            with patch("property_lookup.load_snapshot", side_effect=snapshot):
                report, audit = build_report("0012345678", root, root / "reports", root / "history")
            markup = report.read_text()
            metadata = json.loads(audit.read_text())
            self.assertNotIn('<script>alert("x")</script>', markup)
            self.assertIn("&lt;script&gt;", markup)
            self.assertIn("Recorded assessment · 2025", markup)
            self.assertIn("No matching rows", markup)
            self.assertEqual(metadata["report_sha256"], file_sha256(report))
            self.assertEqual(metadata["property"]["TAXKEY"], "0012345678")
            self.assertEqual(metadata["sales_2024"], [])
            self.assertEqual(metadata["neighborhood_history"]["status"], "not_prepared")
            self.assertIn("Neighborhood history", markup)
            self.assertIn("City-wide Milwaukee history", markup)
            self.assertIn("uwm.edu/marchonmilwaukee/keyterms/open-housing/", markup)
            self.assertEqual(metadata["comparison_homes"]["status"], "subject_unsupported")
            self.assertIn("Comparison homes · 2024 sales", markup)

    def test_report_includes_a_selected_comparison_and_full_audit(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            properties, sales = root / "properties.csv", root / "sales.csv"
            subject = property_row()
            subject.update({"C_A_CLASS":"1","NR_UNITS":"1","YR_ASSMT":"2026","BLDG_AREA":"1000",
                            "LOT_AREA":"5000","YR_BUILT":"1950","BEDROOMS":"3","BATHS":"1","POWDER_ROOMS":"0"})
            candidate = {**subject,"_id":"2","TAXKEY":"0012345679","STREET":"COMPARISON","BLDG_AREA":"1100"}
            sale = {**sale_row(),"taxkey":"0012345679","Units":"1","SoldAsVacantLand":"N"}
            write_csv(properties,PROPERTY_FIELDS,[subject,candidate])
            write_csv(sales,SALES_FIELDS,[sale])
            def snapshot(name, unused):
                path = properties if name == "mprop" else sales
                return path,{"snapshot_id":"invented-"+name,"resource_last_modified":"2026-12-01",
                             "retrieved_at_utc":"2026-12-23T10:00:00+00:00","csv_sha256":file_sha256(path)}
            with patch("property_lookup.load_snapshot",side_effect=snapshot):
                report,audit = build_report("0012345678",root,root/'reports',root/'history')
            metadata = json.loads(audit.read_text())
            comparison = metadata['comparison_homes']
            self.assertEqual(comparison['status'],'matches')
            self.assertEqual(comparison['candidate_pool'][0]['taxkey'],'0012345679')
            self.assertIn('100-102 N COMPARISON ST',report.read_text())
            self.assertIn('+100 sq ft',report.read_text())
            self.assertEqual(comparison['inputs']['sales_csv_sha256'],file_sha256(sales))
            self.assertEqual(metadata['report_sha256'],file_sha256(report))


if __name__ == "__main__":
    unittest.main()
