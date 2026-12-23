"""Geographic source checks use invented polygons and injected network responses."""

import copy
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from history_sources import download_archive, download_parcel, index_archive, load_snapshot, polygon_geometry, validate_parcels


def polygon(west=-87.95, south=43.02, width=.001, height=.001):
    return {"type": "Polygon", "coordinates": [[[west,south],[west+width,south],
            [west+width,south+height],[west,south+height],[west,south]]]}


def archive_feature(area_id=1, grade="D", geometry=None):
    return {"type": "Feature", "properties": {"area_id": area_id, "city_id": 201,
            "label": f"{grade}{area_id}" if grade else "Industrial", "grade": grade,
            "residential": grade is not None}, "geometry": geometry or polygon()}


def collection(*features):
    return {"type": "FeatureCollection", "features": list(features)}


def parcel_feature(key="0012345678", object_id=10, geometry=None):
    return {"type": "Feature", "properties": {"TAXKEY": key, "OBJECTID": object_id, "GIS_DATETIME": None},
            "geometry": geometry or polygon()}


class HistorySourceTests(unittest.TestCase):
    def test_wrong_city_duplicate_ids_and_unknown_categories_are_rejected(self):
        feature = archive_feature()
        for mutate in (lambda f: f["properties"].update(city_id=999),
                       lambda f: f["properties"].update(grade="Z"),
                       lambda f: f["properties"].update(label="A1")):
            changed = copy.deepcopy(feature)
            mutate(changed)
            with self.assertRaises(ValueError):
                index_archive(collection(changed))
        with self.assertRaises(ValueError):
            index_archive(collection(feature, feature))
        self.assertEqual(len(index_archive(collection(archive_feature(2, None)))), 1)
        suburban = archive_feature()
        suburban["properties"]["label"] = "S-D1"
        self.assertEqual(len(index_archive(collection(suburban))), 1)

    def test_invalid_projected_and_wrong_crs_geometry_are_rejected(self):
        for geometry in ({"type":"Point","coordinates":[-87.95,43.02]}, polygon(500000, 4700000),
                         {"type":"Polygon","coordinates":[[[-87.95,43.02],[-87.94,43.03],[-87.94,43.02],[-87.95,43.03],[-87.95,43.02]]]}):
            with self.assertRaises(ValueError):
                polygon_geometry(geometry)
        data = collection(archive_feature())
        data["crs"] = {"properties":{"name":"EPSG:3857"}}
        with self.assertRaises(ValueError):
            index_archive(data)

    def test_zero_and_ambiguous_parcel_matches_remain_distinct(self):
        self.assertEqual(validate_parcels(collection(), "0012345678"), [])
        self.assertEqual(len(validate_parcels(collection(parcel_feature(), parcel_feature(object_id=11)), "0012345678")), 2)
        with self.assertRaises(ValueError):
            validate_parcels(collection(parcel_feature(key="9999999999")), "0012345678")

    def test_archive_cache_integrity_and_refresh_preserve_earlier_versions(self):
        with tempfile.TemporaryDirectory() as directory, patch("history_sources.ARCHIVE_COUNT", 1):
            root = Path(directory)
            _, first = download_archive(root, fetch=lambda url: collection(archive_feature()))
            def no_network(url):
                self.fail("A verified cached archive must not access the network")
            self.assertEqual(download_archive(root, fetch=no_network)[1], first)
            _, second = download_archive(root, True, lambda url: collection(archive_feature()))
            self.assertNotEqual(first["snapshot_id"], second["snapshot_id"])
            self.assertTrue((root / "milwaukee_1937" / first["snapshot_id"]).exists())
            path = root / "milwaukee_1937" / second["snapshot_id"] / "geometry.geojson"
            path.write_text(path.read_text().replace('"D1"', '"D2"'))
            with self.assertRaises(ValueError):
                load_snapshot("archive", root)

    def test_incomplete_parcel_response_preserves_previous_pointer(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            def complete(url):
                return {"objectIds":[10]} if "returnIdsOnly" in url else collection(parcel_feature())
            _, first = download_parcel("0012345678", root, fetch=complete)
            def incomplete(url):
                return {"objectIds":[10,11]} if "returnIdsOnly" in url else collection(parcel_feature())
            with self.assertRaises(ValueError):
                download_parcel("0012345678", root, True, incomplete)
            self.assertEqual(load_snapshot("parcel", root, "0012345678")[1], first)


if __name__ == "__main__":
    unittest.main()
