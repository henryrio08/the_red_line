"""Protect descriptive distances, unresolved condition, and unchanged comparison selection."""

import copy
import sys
import unittest
from pathlib import Path

from pyproj import Geod

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from comparison_review import build_review, parcel_location, record_checks
from history_sources import download_parcel
from prepare_comparison_locations import prepare_locations
from test_history_sources import collection, parcel_feature, polygon
from test_comparison_homes import home, sale
import test_comparison_homes as comparison_fixtures


SUBJECT = "0012345678"
OTHER = "0012345679"


def cache_parcel(root, key, features):
    return download_parcel(key, root, fetch=lambda url: (
        {"objectIds": [feature['properties']['OBJECTID'] for feature in features]}
        if "returnIdsOnly" in url else collection(*features)))


class ComparisonReviewTests(unittest.TestCase):
    def setUp(self):
        self.fixture = comparison_fixtures.ComparisonHomeTests()
        self.fixture.setUp()
        self.addCleanup(self.fixture.doCleanups)
        self.root = self.fixture.root / 'geometry'
        self.comparisons = self.fixture.build([home(), home(OTHER)], [sale()])

    def test_record_disagreements_are_explicit_and_not_condition_findings(self):
        checks = record_checks(sale(Year_Built='1940', Bdrms='4', Fbath='NULL', Hbath='0'), home())
        indexed = {row['label']: row for row in checks}
        self.assertEqual(indexed['Year built']['status'], 'different_recorded_values')
        self.assertEqual(indexed['Bedrooms']['status'], 'different_recorded_values')
        self.assertEqual(indexed['Full baths']['status'], 'not_comparable')
        self.assertEqual(indexed['Half baths']['status'], 'same_recorded_value')
        self.assertNotIn('FinishedSqft', {row['sale_field'] for row in checks})
        self.assertEqual(indexed['Full baths']['sale_raw'], 'NULL')
        for raw in ('NaN', 'Infinity', '', '-1', '1.5'):
            self.assertEqual(record_checks(sale(Bdrms=raw), home())[2]['status'], 'not_comparable')

    def test_distances_use_metric_centroids_with_source_identity_and_do_not_mutate_ranking(self):
        cache_parcel(self.root, SUBJECT, [parcel_feature()])
        cache_parcel(self.root, OTHER, [parcel_feature(OTHER, geometry=polygon(south=43.03))])
        before = copy.deepcopy(self.comparisons)
        review = build_review(self.comparisons, {'snapshot_id': 'property-version'}, {'snapshot_id': 'sale-version'}, self.root)
        candidate = review['candidates'][0]
        _, _, expected = Geod(ellps='WGS84').inv(-87.9495, 43.0205, -87.9495, 43.0305)
        self.assertAlmostEqual(candidate['distance_m'], expected, delta=expected*.001)
        self.assertAlmostEqual(candidate['distance_miles']*1609.344, candidate['distance_m'])
        self.assertEqual(candidate['location']['source']['taxkey'], OTHER)
        self.assertIn('sha256', candidate['location']['source'])
        self.assertEqual(review['record_sources']['mprop']['snapshot_id'], 'property-version')
        self.assertEqual(candidate['condition_status'], 'not_established')
        self.assertEqual(self.comparisons, before)
        self.assertEqual(review['inputs'], before['inputs'])

    def test_missing_subject_is_not_zero_distance(self):
        cache_parcel(self.root, OTHER, [parcel_feature(OTHER)])
        result = build_review(self.comparisons, {}, {}, self.root)
        self.assertEqual(result['subject_location']['status'], 'not_prepared')
        self.assertEqual(result['candidates'][0]['location']['status'], 'available')
        self.assertIsNone(result['candidates'][0]['distance_m'])
        self.assertEqual(result['available_distance_count'], 0)

    def test_zero_and_multiple_feature_matches_remain_distinct(self):
        cache_parcel(self.root, SUBJECT, [])
        cache_parcel(self.root, OTHER, [parcel_feature(OTHER), parcel_feature(OTHER, object_id=11)])
        self.assertEqual(parcel_location(SUBJECT, self.root)['status'], 'parcel_not_found')
        self.assertEqual(parcel_location(OTHER, self.root)['status'], 'ambiguous_parcel')
        self.assertIsNone(build_review(self.comparisons, {}, {}, self.root)['candidates'][0]['distance_m'])

    def test_identical_centers_retain_a_measured_zero(self):
        cache_parcel(self.root, SUBJECT, [parcel_feature()])
        cache_parcel(self.root, OTHER, [parcel_feature(OTHER)])
        result = build_review(self.comparisons, {}, {}, self.root)
        self.assertEqual(result['candidates'][0]['distance_m'], 0)
        self.assertEqual(result['available_distance_count'], 1)

    def test_corrupt_prepared_geometry_is_rejected(self):
        _, meta = cache_parcel(self.root, OTHER, [parcel_feature(OTHER)])
        path = self.root/'parcels'/OTHER/meta['snapshot_id']/'geometry.geojson'
        path.write_text('{}')
        with self.assertRaises(ValueError): build_review(self.comparisons, {}, {}, self.root)

    def test_preparation_and_review_use_only_subject_and_displayed_candidates(self):
        hidden = copy.deepcopy(self.comparisons['candidate_pool'][0])
        hidden.update(taxkey='0012345680', displayed=False, rank=2)
        self.comparisons['candidate_pool'].append(hidden)
        calls = []
        def download(key, root, refresh):
            calls.append((key, refresh))
            return {}, {'taxkey': key, 'feature_count': 1}
        sources = prepare_locations(self.comparisons, self.root, True, download)
        self.assertEqual(calls, [(SUBJECT, True), (OTHER, True)])
        self.assertEqual(len(sources), 2)
        result = build_review(self.comparisons, {}, {}, self.root)
        self.assertEqual([candidate['taxkey'] for candidate in result['candidates']], [OTHER])
        self.assertEqual(result['displayed_count'], 1)

    def test_multipart_parcel_centroid_uses_all_parts(self):
        first, second = polygon(), polygon(west=-87.93)
        geometry = {'type': 'MultiPolygon', 'coordinates': [first['coordinates'], second['coordinates']]}
        cache_parcel(self.root, SUBJECT, [parcel_feature()])
        cache_parcel(self.root, OTHER, [parcel_feature(OTHER, geometry=geometry)])
        result = build_review(self.comparisons, {}, {}, self.root)
        self.assertGreater(result['candidates'][0]['distance_m'], 750)
        self.assertLess(result['candidates'][0]['distance_m'], 900)


if __name__ == '__main__':
    unittest.main()
