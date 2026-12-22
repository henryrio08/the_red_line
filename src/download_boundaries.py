"""Download and verify Census 2020 tract polygons for Milwaukee County."""

import argparse
import json
import math
import tempfile
import ssl
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen

import certifi

from hmda import COUNTY, PROJECT_ROOT, file_sha256, has_usable_tract, write_json

LAYER_URL = "https://tigerweb.geo.census.gov/arcgis/rest/services/Census2020/tigerWMS_Census2020/MapServer/6"
DEFAULT_BOUNDARIES = PROJECT_ROOT / "data/raw/milwaukee_tracts_2020.geojson"
WHERE = "GEOID LIKE '55079%'"


def index_boundaries(collection):
    """Validate identifiers and geographic polygon coordinates, then index by ID."""
    if collection.get("type") != "FeatureCollection" or not isinstance(collection.get("features"), list):
        raise ValueError("Expected a GeoJSON FeatureCollection")
    indexed = {}
    for feature in collection["features"]:
        if feature.get("type") != "Feature":
            raise ValueError("Expected GeoJSON features")
        properties = feature.get("properties") or {}
        geoid = properties.get("GEOID", "")
        if not isinstance(geoid, str) or not has_usable_tract(geoid):
            raise ValueError("A boundary has an invalid Milwaukee County tract ID")
        if properties.get("STATE") != "55" or properties.get("COUNTY") != "079":
            raise ValueError("A boundary belongs to another county")
        if geoid in indexed:
            raise ValueError(f"Duplicate boundary ID: {geoid}")
        geometry = feature.get("geometry") or {}
        coordinates = geometry.get("coordinates")
        if geometry.get("type") not in {"Polygon", "MultiPolygon"} or not coordinates:
            raise ValueError(f"Missing polygon geometry: {geoid}")
        polygons = [coordinates] if geometry["type"] == "Polygon" else coordinates
        for polygon in polygons:
            if not isinstance(polygon, list) or not polygon:
                raise ValueError(f"Empty polygon: {geoid}")
            for ring in polygon:
                if not isinstance(ring, list) or len(ring) < 4 or ring[0] != ring[-1]:
                    raise ValueError(f"Invalid polygon ring: {geoid}")
                for point in ring:
                    if not isinstance(point, list) or len(point) < 2 or any(
                        not isinstance(value, (int, float)) or not math.isfinite(value)
                        for value in point[:2]
                    ) or not (-180 <= point[0] <= 180 and -90 <= point[1] <= 90):
                        raise ValueError(f"Expected longitude/latitude coordinates: {geoid}")
        indexed[geoid] = feature
    if not indexed:
        raise ValueError("The boundary collection is empty")
    return indexed


def request_json(url):
    request = Request(url, headers={"User-Agent": "TheRedLine/0.1 educational research"})
    context = ssl.create_default_context(cafile=certifi.where())
    with urlopen(request, timeout=30, context=context) as response:
        result = json.load(response)
    if not isinstance(result, dict) or "error" in result:
        raise ValueError(f"Census returned an unexpected response: {result.get('error') if isinstance(result, dict) else 'not an object'}")
    return result


def download(destination=DEFAULT_BOUNDARIES, refresh=False, fetch=request_json):
    metadata_path = destination.with_suffix(".metadata.json")
    if destination.exists() and metadata_path.exists() and not refresh:
        metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
        if not isinstance(metadata, dict) or metadata.get("layer_url") != LAYER_URL or metadata.get("sha256") != file_sha256(destination):
            raise ValueError("Cached boundaries do not match their metadata; use --refresh")
        indexed = index_boundaries(json.loads(destination.read_text(encoding="utf-8")))
        if len(indexed) != metadata.get("feature_count"):
            raise ValueError("Cached boundary count disagrees with metadata; use --refresh")
        return metadata

    ids_url = LAYER_URL + "/query?" + urlencode({"f": "json", "where": WHERE, "returnIdsOnly": "true"})
    object_ids = fetch(ids_url).get("objectIds")
    if not isinstance(object_ids, list) or not object_ids or len(set(object_ids)) != len(object_ids):
        raise ValueError("Census did not report a valid set of county tract IDs")
    expected_count = len(object_ids)
    query_url = LAYER_URL + "/query?" + urlencode({
        "f": "geojson", "where": WHERE, "outFields": "GEOID,NAME,STATE,COUNTY,TRACT,AREALAND,AREAWATER",
        "returnGeometry": "true", "outSR": "4326",
    })
    collection = fetch(query_url)
    indexed = index_boundaries(collection)
    if collection.get("exceededTransferLimit") or len(indexed) != expected_count:
        raise ValueError("Census returned an incomplete boundary set; no files saved")

    destination.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".boundaries-", dir=destination.parent) as directory:
        temporary = Path(directory)
        temporary_geojson = temporary / "boundaries.geojson"
        write_json(temporary_geojson, collection)
        metadata = {
            "format_version": 1, "publisher": "U.S. Census Bureau", "vintage": "2020",
            "county_code": COUNTY, "layer_url": LAYER_URL, "query_url": query_url,
            "ids_url": ids_url, "feature_count": len(indexed), "crs": "EPSG:4326",
            "sha256": file_sha256(temporary_geojson),
            "retrieved_at_utc": datetime.now(timezone.utc).isoformat(),
            "geometry_note": "Census GeoJSON returned in longitude/latitude; no local simplification applied.",
        }
        write_json(temporary / "metadata.json", metadata)
        temporary_geojson.replace(destination)
        (temporary / "metadata.json").replace(metadata_path)
    return metadata


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=DEFAULT_BOUNDARIES)
    parser.add_argument("--refresh", action="store_true")
    args = parser.parse_args()
    try:
        metadata = download(args.output, args.refresh)
    except (OSError, ValueError) as error:
        parser.exit(1, f"Could not obtain Census boundaries: {error}\n")
    print(f"Verified {metadata['feature_count']} Census 2020 tract boundaries: {args.output}")


if __name__ == "__main__":
    main()
