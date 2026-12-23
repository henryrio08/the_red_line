"""Protect spatial distinctions and sourced narrative behavior with small hand-checkable shapes."""

import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from neighborhood_history import build_history, intersect_areas, load_context, render_cards
from test_history_sources import archive_feature, collection, parcel_feature, polygon


class NeighborhoodHistoryTests(unittest.TestCase):
    def test_full_coverage_and_outside_coverage_are_distinct(self):
        parcel = collection(parcel_feature())
        matched = intersect_areas(parcel, collection(archive_feature()), "0012345678")
        self.assertEqual(matched["status"], "mapped")
        self.assertAlmostEqual(matched["covered_share"], 1)
        outside = intersect_areas(parcel, collection(archive_feature(geometry=polygon(-88.0))), "0012345678")
        self.assertEqual(outside["status"], "outside_coverage")
        self.assertEqual(outside["covered_share"], 0)

    def test_mixed_and_partially_unmapped_parcels_preserve_all_shares(self):
        parcel = collection(parcel_feature(geometry=polygon(width=.002)))
        archive = collection(archive_feature(1, "C"), archive_feature(2, "D", polygon(-87.949)))
        result = intersect_areas(parcel, archive, "0012345678")
        self.assertEqual(result["status"], "multiple_areas")
        self.assertEqual({area["grade"] for area in result["areas"]}, {"C", "D"})
        self.assertAlmostEqual(sum(area["parcel_share"] for area in result["areas"]), 1, places=4)
        partial = intersect_areas(parcel, collection(archive_feature()), "0012345678")
        self.assertEqual(partial["status"], "partial_coverage")
        self.assertAlmostEqual(partial["uncovered_share"], .5, places=4)

    def test_overlapping_archival_areas_use_union_coverage(self):
        parcel = collection(parcel_feature())
        result = intersect_areas(parcel, collection(archive_feature(1, "C"), archive_feature(2, "D")), "0012345678")
        self.assertEqual(result["status"], "source_overlap")
        self.assertAlmostEqual(result["covered_share"], 1)
        self.assertAlmostEqual(result["overlapping_share"], 1)
        self.assertEqual(len(result["areas"]), 2)

    def test_nonresidential_missing_and_ambiguous_states(self):
        archive = collection(archive_feature(2, None))
        result = intersect_areas(collection(parcel_feature()), archive, "0012345678")
        self.assertIsNone(result["areas"][0]["grade"])
        self.assertEqual(intersect_areas(collection(), archive, "0012345678")["status"], "parcel_not_found")
        self.assertEqual(intersect_areas(collection(parcel_feature(), parcel_feature(object_id=11)), archive, "0012345678")["status"], "ambiguous_parcel")

    def test_near_boundary_is_a_review_flag_even_without_overlap(self):
        # A .0001-degree gap in longitude is about eight metres here.
        result = intersect_areas(collection(parcel_feature()), collection(archive_feature(geometry=polygon(-87.9489))), "0012345678")
        self.assertEqual(result["status"], "outside_coverage")
        self.assertTrue(result["boundary_review"])

    def test_curated_area_card_requires_matching_geometry_and_keeps_citations(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for path in (root / 'milwaukee_1937', root / 'parcels/0012345678'):
                path.mkdir(parents=True)
                (path / 'latest.json').write_text('{}')
            feature = archive_feature(6305, "D")
            feature["properties"]["label"] = "D5"
            def snapshot(kind, *args):
                return (collection(feature) if kind == "archive" else collection(parcel_feature())), {"sha256":"invented"}
            with patch("neighborhood_history.load_snapshot", side_effect=snapshot):
                history = build_history("0012345678", root)
            self.assertEqual(len(history["cards"]), 4)
            self.assertIn("Racial prejudice", render_cards(history))
            self.assertIn("area_descriptions/D5", render_cards(history))
            self.assertIn("City-wide Milwaukee history", render_cards(history))
            history["cards"][0]["body"] = "<script>alert('x')</script>"
            self.assertNotIn("<script>", render_cards(history))

    def test_unprepared_history_is_not_presented_as_outside_coverage(self):
        with tempfile.TemporaryDirectory() as directory:
            history = build_history("0012345678", Path(directory))
        self.assertEqual(history["status"], "not_prepared")
        self.assertEqual(len(history["cards"]), 3)
        self.assertEqual(history["sources"], {})

    def test_missing_citation_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            context = load_context()
            context["city_card"]["sources"] = []
            path = Path(directory) / 'context.json'
            path.write_text(json.dumps(context))
            with self.assertRaises(ValueError):
                load_context(path)


if __name__ == "__main__":
    unittest.main()
