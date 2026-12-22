"""Validate boundary downloads without making network requests."""

import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from download_boundaries import download, index_boundaries


def feature(geoid="55079000100"):
    return {"type": "Feature", "properties": {"GEOID": geoid, "NAME": "Tract 1", "STATE": "55", "COUNTY": "079"},
            "geometry": {"type": "Polygon", "coordinates": [[[-88,43],[-87.9,43],[-87.9,43.1],[-88,43]]]}}


def collection(*features):
    return {"type": "FeatureCollection", "features": list(features)}


class BoundaryTests(unittest.TestCase):
    def test_duplicate_and_wrong_county_ids_are_rejected(self):
        for data in (collection(feature(), feature()), collection(feature("55089000100"))):
            with self.assertRaises(ValueError):
                index_boundaries(data)

    def test_invalid_geometry_is_rejected(self):
        for geometry in (None, {"type": "Point", "coordinates": [-88,43]},
                         {"type": "Polygon", "coordinates": [[[900000,400000], [1,2], [3,4], [900000,400000]]]}):
            value = feature()
            value["geometry"] = geometry
            with self.assertRaises(ValueError):
                index_boundaries(collection(value))

    def test_download_cache_and_partial_response(self):
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory)/"tracts.geojson"
            calls = []
            def fetch(url):
                calls.append(url)
                return {"objectIds": [1]} if "returnIdsOnly" in url else collection(feature())
            result = download(target, fetch=fetch)
            self.assertEqual(result["feature_count"], 1)
            self.assertEqual(len(calls), 2)
            self.assertEqual(download(target, fetch=lambda _: self.fail("Cache made a request")), result)
            original = target.read_bytes()
            def incomplete(url):
                return {"objectIds": [1, 2]} if "returnIdsOnly" in url else collection(feature())
            with self.assertRaisesRegex(ValueError, "incomplete"):
                download(target, refresh=True, fetch=incomplete)
            self.assertEqual(target.read_bytes(), original)
            target.write_text(json.dumps(collection(feature("55079000200"))))
            with self.assertRaisesRegex(ValueError, "metadata"):
                download(target, fetch=fetch)


if __name__ == "__main__":
    unittest.main()
