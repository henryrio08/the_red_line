"""Check file exports and reconciliation using hand-countable sample records."""

import csv
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from hmda import COHORT_AUDIT_NAME, COHORT_CSV_NAME, file_sha256
from prepare_hmda import prepare
from summarize_tracts import SUMMARY_CSV_NAME, summarize


def application(**changes):
    row = {
        "activity_year": "2024", "county_code": "55079", "census_tract": "55079000100",
        "action_taken": "1", "loan_type": "1", "loan_purpose": "1", "occupancy_type": "1",
        "lien_status": "1", "construction_method": "1", "total_units": "1",
        "reverse_mortgage": "2", "open-end_line_of_credit": "2",
        "business_or_commercial_purpose": "2",
    }
    return row | changes


class PipelineTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.source = self.root / "raw.csv"
        self.output = self.root / "processed"

    def write_source(self, rows):
        with self.source.open("w", newline="", encoding="utf-8-sig") as file:
            writer = csv.DictWriter(file, fieldnames=list(application()), lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)

    def sample_rows(self):
        return [
            application(), application(action_taken="2"), application(action_taken="3"),
            application(action_taken="3", census_tract="NA"),
            application(action_taken="4"), application(action_taken="6"),
            application(action_taken="3", reverse_mortgage="1111"),
            application(county_code="55089"), application(action_taken="3", occupancy_type="3"),
        ]

    def test_preparation_reconciles_and_preserves_source(self):
        self.write_source(self.sample_rows())
        original = self.source.read_bytes()
        audit = prepare(self.source, self.output)
        self.assertEqual(self.source.read_bytes(), original)
        self.assertEqual(audit["raw_rows"], 9)
        self.assertEqual(audit["selected_rows"], 4)
        self.assertEqual(audit["county_summary"]["n_denied"], 2)
        self.assertEqual(audit["county_summary"]["denial_rate"], 0.5)
        self.assertEqual(audit["unlocated_summary"]["n_decisions"], 1)
        self.assertEqual(sum(stage["removed"] for stage in audit["filters"]) + 4, 9)
        reverse = next(stage for stage in audit["filters"] if stage["name"] == "not_reverse")
        self.assertEqual(reverse["excluded_values"], {"1111": 1})
        self.assertEqual(file_sha256(self.output / COHORT_CSV_NAME), audit["cohort_sha256"])
        saved = json.loads((self.output / COHORT_AUDIT_NAME).read_text())
        self.assertEqual(saved, audit)

    def test_empty_input_has_header_and_missing_rate(self):
        self.write_source([])
        audit = prepare(self.source, self.output)
        self.assertEqual(audit["selected_rows"], 0)
        self.assertIsNone(audit["county_summary"]["denial_rate"])
        with (self.output / COHORT_CSV_NAME).open(newline="") as file:
            self.assertEqual(list(csv.DictReader(file)), [])

    def test_repeated_records_are_preserved(self):
        self.write_source([application(), application()])
        self.assertEqual(prepare(self.source, self.output)["selected_rows"], 2)

    def test_invalid_source_does_not_replace_previous_exports(self):
        self.write_source([application()])
        prepare(self.source, self.output)
        paths = [self.output / COHORT_CSV_NAME, self.output / COHORT_AUDIT_NAME]
        before = [path.read_bytes() for path in paths]
        self.write_source([application(action_taken="9")])
        with self.assertRaisesRegex(ValueError, "Unknown action"):
            prepare(self.source, self.output)
        self.assertEqual([path.read_bytes() for path in paths], before)

    def prepare_sample(self):
        self.write_source(self.sample_rows())
        prepare(self.source, self.output)
        return self.output / COHORT_CSV_NAME, self.output / COHORT_AUDIT_NAME

    def test_aggregation_keeps_unlocated_records_in_county_totals(self):
        cohort, audit = self.prepare_sample()
        metadata = summarize(cohort, audit, self.output, minimum=3)
        self.assertEqual(metadata["county_summary"]["n_decisions"], 4)
        self.assertEqual(metadata["located_summary"]["n_decisions"], 3)
        self.assertEqual(metadata["unlocated_summary"]["n_denied"], 1)
        self.assertEqual(metadata["displayed_tract_count"], 1)
        self.assertFalse(metadata["boundary_joined"])
        self.assertEqual(metadata["summary_csv_sha256"], file_sha256(self.output / SUMMARY_CSV_NAME))
        with (self.output / SUMMARY_CSV_NAME).open(newline="") as file:
            rows = list(csv.DictReader(file))
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["geoid"], "55079000100")
        self.assertEqual(rows[0]["display_status"], "enough_data")
        self.assertAlmostEqual(float(rows[0]["display_denial_rate"]), 1 / 3)

    def test_low_count_rates_are_blank_for_display_but_counts_remain(self):
        cohort, audit = self.prepare_sample()
        summarize(cohort, audit, self.output, minimum=4)
        with (self.output / SUMMARY_CSV_NAME).open(newline="") as file:
            row = next(csv.DictReader(file))
        self.assertEqual(row["display_status"], "low_count")
        self.assertEqual(row["display_denial_rate"], "")
        self.assertEqual(row["n_decisions"], "3")
        self.assertAlmostEqual(float(row["denial_rate"]), 1 / 3)

    def test_summary_rejects_a_mismatched_file_or_audit(self):
        cohort, audit_path = self.prepare_sample()
        original = cohort.read_bytes()
        cohort.write_bytes(original + b'\n')
        with self.assertRaisesRegex(ValueError, "does not match"):
            summarize(cohort, audit_path, self.output)
        cohort.write_bytes(original)
        audit = json.loads(audit_path.read_text())
        audit["county_summary"]["n_denied"] = 0
        audit_path.write_text(json.dumps(audit))
        with self.assertRaisesRegex(ValueError, "totals disagree"):
            summarize(cohort, audit_path, self.output)

    def test_summary_rejects_nonpositive_thresholds(self):
        cohort, audit = self.prepare_sample()
        with self.assertRaisesRegex(ValueError, "at least 1"):
            summarize(cohort, audit, self.output, minimum=0)

    def test_empty_cohort_produces_no_observed_tracts(self):
        self.write_source([])
        prepare(self.source, self.output)
        metadata = summarize(self.output / COHORT_CSV_NAME, self.output / COHORT_AUDIT_NAME, self.output)
        self.assertEqual(metadata["observed_tract_count"], 0)
        self.assertIsNone(metadata["county_summary"]["denial_rate"])

    def test_county_rate_uses_counts_rather_than_mean_tract_rates(self):
        self.write_source([
            application(census_tract="55079000100"),
            application(census_tract="55079000100"),
            application(census_tract="55079000100"),
            application(action_taken="3", census_tract="55079000200"),
        ])
        prepare(self.source, self.output)
        metadata = summarize(self.output / COHORT_CSV_NAME, self.output / COHORT_AUDIT_NAME, self.output)
        self.assertEqual(metadata["county_summary"]["denial_rate"], 0.25)


if __name__ == "__main__":
    unittest.main()
