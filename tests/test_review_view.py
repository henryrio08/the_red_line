"""Keep review labels honest, sourced, escaped, and distinct from completed inspections."""

import copy
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))

from comparison_review import build_review
from property_lookup import number_label
from comparison_view import render_comparisons
from review_view import geometry_dates, render_candidate_review, render_review_overview
from test_comparison_homes import home, sale
from test_property_lookup import ReportMarkup
import test_comparison_homes as comparison_fixtures


class ReviewViewTests(unittest.TestCase):
    def setUp(self):
        self.fixture = comparison_fixtures.ComparisonHomeTests()
        self.fixture.setUp()
        self.addCleanup(self.fixture.doCleanups)
        self.comparisons = self.fixture.build([home(), home('0012345679')], [sale(Year_Built='1940')])
        metadata = {'resource_last_modified': '2026-12-01', 'retrieved_at_utc': '2026-12-23T10:00:00+00:00'}
        self.review = build_review(self.comparisons, metadata, metadata, self.fixture.root/'geometry')

    def test_unavailable_location_and_unverified_condition_remain_explicit(self):
        markup = render_comparisons(self.comparisons, number_label, self.review)
        self.assertIn('Unavailable: parcel geometry not prepared', markup)
        self.assertNotIn('0.00 mi', markup)
        self.assertIn('Condition:</strong> Not established', markup)
        self.assertIn('Recorded values differ', markup)
        overview = render_review_overview(self.review)
        self.assertIn('Distances available for 0 of 1', overview)
        self.assertIn('Subject condition: Not established', overview)
        self.assertIn('Evidence still needed', overview)
        self.assertIn('does not save new observations', overview)

    def test_measured_zero_and_tiny_distances_are_not_missing(self):
        item = copy.deepcopy(self.review['candidates'][0])
        for distance, label in ((0, '0.00 mi'), (.001, 'less than 0.01 mi'), (1.23456, '1.23 mi')):
            item['distance_miles'] = distance
            markup = render_candidate_review(item, self.review['subject_location'])
            self.assertIn(label, markup)
            self.assertIn('straight line between parcel centers', markup)

    def test_raw_fields_and_source_metadata_are_escaped(self):
        item = copy.deepcopy(self.review['candidates'][0])
        item['sale_style_raw'] = '<script>alert(1)</script>'
        item['record_checks'][0]['sale_raw'] = '<img src=x onerror=alert(1)>'
        item['location']['source'] = {'source_geometry_timestamps': [0], 'retrieved_at_utc': '<script>', 'snapshot_id': '<img>'}
        markup = render_candidate_review(item, self.review['subject_location'])
        self.assertNotIn('<script>', markup)
        self.assertNotIn('<img', markup)
        self.assertIn('&lt;script&gt;', markup)
        self.assertIn('&lt;img', markup)

    def test_geometry_dates_do_not_substitute_retrieval_for_unknown_source_time(self):
        self.assertEqual(geometry_dates({'source_geometry_timestamps': [0, None, '1767225600000', float('inf')]}),
                         ', '.join(['Not established']*4))
        self.assertEqual(geometry_dates({'source_geometry_timestamps': [1767225600000]}), '2026-01-01T00:00:00+00:00')
        self.assertEqual(geometry_dates({}), 'Not established')

    def test_screen_and_print_details_keep_the_same_evidence_without_mutating_inputs(self):
        before = copy.deepcopy((self.comparisons, self.review))
        markup = render_comparisons(self.comparisons, number_label, self.review)
        document = ReportMarkup(markup)
        screen = document.with_class('screen-details')
        printed = document.with_class('print-details')
        self.assertEqual(len(screen), 3)  # Location checks, repeat sales and selection accounting.
        self.assertEqual(len(printed), len(screen))
        titles = []
        for interactive, static in zip(screen, printed):
            summary = next(node for node in interactive.children
                           if not isinstance(node, str) and node.tag == 'summary')
            label = next(node for node in static.children
                         if not isinstance(node, str) and 'disclosure-title' in node.attrs.get('class', '').split())
            self.assertEqual(summary.text(), label.text())
            titles.append(summary.text())
            screen_body = ' '.join(node if isinstance(node, str) else node.text()
                                   for node in interactive.children if node is not summary)
            print_body = ' '.join(node if isinstance(node, str) else node.text()
                                  for node in static.children if node is not label)
            self.assertEqual(' '.join(screen_body.split()), ' '.join(print_body.split()))
            self.assertNotIn('open', interactive.attrs)
        self.assertEqual(set(titles), {'Location sources and sale/current checks',
                                      'Sale record and repeat sales', 'Selection rules and source-row accounting'})
        print_text = ' '.join(node.text() for node in printed)
        for fact in ('Recorded values differ', 'source row 1', 'Source rows: 1'):
            self.assertIn(fact, print_text)
        self.assertIn('Parcel geometry not prepared', print_text)
        self.assertEqual((self.comparisons, self.review), before)


if __name__ == '__main__':
    unittest.main()
