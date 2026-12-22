"""Small examples checking the analysis rules independently of the real CSV."""

import sys
import unittest
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from hmda import (  # noqa: E402
    COHORT_FILTERS,
    check_columns,
    check_output_paths,
    check_row,
    decision_summary,
    has_usable_tract,
    is_cohort_member,
)


def eligible_row():
    return {field: sorted(allowed)[0] for _, field, allowed in COHORT_FILTERS} | {
        "census_tract": "55079000100"
    }


class CohortRulesTests(unittest.TestCase):
    def test_eligible_application_and_all_loan_types(self):
        for loan_type in ("1", "2", "3", "4"):
            self.assertTrue(is_cohort_member(eligible_row() | {"loan_type": loan_type}))

    def test_each_filter_can_exclude_a_record(self):
        for name, field, _ in COHORT_FILTERS:
            with self.subTest(filter=name):
                self.assertFalse(is_cohort_member(eligible_row() | {field: "unexpected"}))

    def test_exempt_product_flags_are_excluded(self):
        for field in ("reverse_mortgage", "open-end_line_of_credit", "business_or_commercial_purpose"):
            self.assertFalse(is_cohort_member(eligible_row() | {field: "1111"}))

    def test_only_decisions_enter_the_rate(self):
        result = decision_summary(Counter({"1": 2, "2": 1, "3": 1, "4": 50, "6": 30}))
        self.assertEqual(result["n_decisions"], 4)
        self.assertEqual(result["denial_rate"], 0.25)

    def test_zero_decisions_is_missing_and_zero_denials_is_zero(self):
        self.assertIsNone(decision_summary(Counter())["denial_rate"])
        self.assertEqual(decision_summary(Counter({"1": 1}))["denial_rate"], 0)

    def test_tracts_require_ascii_digits_and_the_county_prefix(self):
        self.assertTrue(has_usable_tract("55079000100"))
        for value in ("NA", "", "5507900100", "55089000100", "55079０００１００"):
            self.assertFalse(has_usable_tract(value))

    def test_headers_reject_missing_and_duplicate_columns(self):
        with self.assertRaisesRegex(ValueError, "Missing required"):
            check_columns(["action_taken"], {"action_taken", "census_tract"})
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            check_columns(["action_taken", "action_taken"], {"action_taken"})

    def test_rows_reject_shape_errors_and_unknown_actions(self):
        for row in ({"action_taken": "1", "income": None}, {"action_taken": "1", None: ["extra"]}, {"action_taken": "9"}):
            with self.assertRaises(ValueError):
                check_row(row, 2)

    def test_exports_cannot_overwrite_inputs(self):
        with self.assertRaisesRegex(ValueError, "distinct"):
            check_output_paths([Path("source.csv")], [Path("source.csv")])


if __name__ == "__main__":
    unittest.main()
