"""Check useful differences, timing, escaping, and explicit unavailable/no-match views."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from comparison_view import render_comparisons
from property_lookup import number_label
import test_comparison_homes as comparison_fixtures
from test_comparison_homes import home, sale


class ComparisonViewTests(unittest.TestCase):
    def setUp(self):
        self.fixture = comparison_fixtures.ComparisonHomeTests()
        self.fixture.setUp()
        self.addCleanup(self.fixture.doCleanups)

    def test_candidate_shows_signed_differences_sale_dates_and_escaped_addresses(self):
        candidate = home("0012345679", STREET='<script>alert("x")</script>', BLDG_AREA="1100", LOT_AREA="4500")
        result = self.fixture.build([home(),candidate],[sale(Sale_date="07/04/2024",FinishedSqft="900")])
        markup = render_comparisons(result,number_label)
        self.assertNotIn('<script>',markup)
        self.assertIn('&lt;script&gt;',markup)
        self.assertIn('2024-07-04',markup)
        self.assertIn('+100 sq ft (+10.0%)',markup)
        self.assertIn('-500 sq ft (-10.0%)',markup)
        self.assertIn('Sale-file finished area: 900 sq ft',markup)
        self.assertIn('MPROP assessment year 2026',markup)
        self.assertIn('Source rows: 1; eligible sale rows: 1; eligible parcels: 1',markup)

    def test_unavailable_subject_and_empty_search_have_different_views(self):
        unsupported = self.fixture.build([home(C_A_CLASS="5")],[sale()])
        self.assertIn('different comparison definition',render_comparisons(unsupported,number_label))
        incomplete = self.fixture.build([home(BEDROOMS="0")],[sale()])
        self.assertIn('Inputs to review: Bedrooms',render_comparisons(incomplete,number_label))
        empty = self.fixture.build([home(),home("0012345679",BLDG_AREA="2000")],[sale()])
        self.assertIn('No homes meet',render_comparisons(empty,number_label))
        self.assertNotIn('comparison-home-1',render_comparisons(empty,number_label))

    def test_exact_matches_keep_zero_half_baths_and_repeat_sales_visible(self):
        result = self.fixture.build([home(),home("0012345679")],
                                    [sale(),sale(row_id="2",Sale_date="12/01/2024")])
        markup = render_comparisons(result,number_label)
        self.assertIn('Half baths</th><td>0</td><td>same',markup)
        self.assertIn('2 eligible sale row(s)',markup)
        self.assertIn('source row 1',markup)
        self.assertIn('source row 2',markup)


if __name__ == "__main__":
    unittest.main()
