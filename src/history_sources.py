"""Verified parcel and Milwaukee 1937 archive geometry, with versioned local caches."""

import json
import math
import re
import ssl
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen

import certifi
from shapely import get_coordinates
from shapely.geometry import shape

from hmda import PROJECT_ROOT, file_sha256, write_json
from property_sources import normalize_taxkey


DEFAULT_HISTORY = PROJECT_ROOT / "data/raw/history_snapshots"
PARCEL_LAYER = "https://publicmaps.milwaukee.gov/arcgis/rest/services/property/parcels_mprop/FeatureServer/2"
ARCHIVE_URL = "https://dsl.richmond.edu/panorama/redlining/static/citiesData/WIMilwaukeeCo1937/geojson.json"
ARCHIVE_PAGE = "https://dsl.richmond.edu/panorama/redlining/data/WI-MilwaukeeCo"
ARCHIVE_LICENSE = "https://creativecommons.org/licenses/by-nc/2.5/"
ARCHIVE_COUNT = 114
ARCHIVE_CITY_ID = 201
ARCHIVE_YEAR = "1937"


def request_json(url):
    """Read public source JSON; HTML and service errors must not become empty maps."""
    request = Request(url, headers={"User-Agent": "TheRedLine/0.1 educational research", "Accept": "application/json"})
    with urlopen(request, context=ssl.create_default_context(cafile=certifi.where()), timeout=45) as response:
        data = json.load(response)
    if not isinstance(data, dict) or "error" in data:
        raise ValueError("The history source returned an error or unexpected JSON")
    return data


def polygon_geometry(geometry):
    """Accept valid, finite Milwaukee-area longitude/latitude polygons without repairing them."""
    if not isinstance(geometry, dict) or geometry.get("type") not in {"Polygon", "MultiPolygon"}:
        raise ValueError("History matching requires polygon geometry")
    try:
        polygon = shape(geometry)
    except (TypeError, ValueError) as error:
        raise ValueError("Unreadable history polygon geometry") from error
    if polygon.is_empty or not polygon.is_valid or polygon.area <= 0:
        raise ValueError("Invalid or empty history polygon; review the source geometry")
    for x, y in get_coordinates(polygon):
        if not math.isfinite(x) or not math.isfinite(y) or not (-88.3 <= x <= -87.6 and 42.75 <= y <= 43.3):
            raise ValueError("Expected Milwaukee-area longitude/latitude coordinates")
    return polygon


def collection_features(collection):
    if (not isinstance(collection, dict) or collection.get("type") != "FeatureCollection"
            or not isinstance(collection.get("features"), list) or collection.get("exceededTransferLimit")):
        raise ValueError("Expected a complete geographic feature collection")
    crs = collection.get("crs")
    if crs and (not isinstance(crs, dict) or crs.get("properties", {}).get("name") not in {"urn:ogc:def:crs:OGC:1.3:CRS84", "EPSG:4326"}):
        raise ValueError("History inputs must use longitude/latitude coordinates")
    if any(not isinstance(feature, dict) or feature.get("type") != "Feature" for feature in collection["features"]):
        raise ValueError("Expected geographic features")
    return collection["features"]


def index_archive(collection):
    """Check the pinned city, unique IDs, historical categories, and all polygon shapes."""
    indexed = {}
    labels = set()
    for feature in collection_features(collection):
        properties = feature.get("properties") or {}
        area_id, label, grade = properties.get("area_id"), properties.get("label"), properties.get("grade")
        if (type(area_id) is not int or area_id < 1 or area_id in indexed
                or not isinstance(label, str) or not label or label in labels
                or properties.get("city_id") != ARCHIVE_CITY_ID):
            raise ValueError("Invalid, duplicate, or wrong-city historical area")
        if grade not in {"A", "B", "C", "D", None}:
            raise ValueError("Unknown historical grade")
        if grade is None:
            if label not in {"Commercial", "Industrial"}:
                raise ValueError("Review the new ungraded historical category")
        elif not label.removeprefix("S-").startswith(grade) or properties.get("residential") is not True:
            raise ValueError("Historical area label and residential grade disagree")
        polygon_geometry(feature.get("geometry"))
        indexed[area_id] = feature
        labels.add(label)
    if not indexed:
        raise ValueError("The historical area collection is empty")
    return indexed


def validate_parcels(collection, taxkey):
    """Retain zero/multiple matches as explicit states; never choose one silently."""
    taxkey = normalize_taxkey(taxkey)
    features = collection_features(collection)
    seen = set()
    for feature in features:
        properties = feature.get("properties") or {}
        object_id = properties.get("OBJECTID")
        if properties.get("TAXKEY") != taxkey or type(object_id) is not int or object_id in seen:
            raise ValueError("Parcel geometry has a mismatched taxkey or repeated object ID")
        polygon_geometry(feature.get("geometry"))
        seen.add(object_id)
    return features


def snapshot_directory(root, kind, taxkey=None):
    if kind == "archive":
        return root / "milwaukee_1937"
    if kind == "parcel":
        return root / "parcels" / normalize_taxkey(taxkey)
    raise ValueError("Unknown history snapshot kind")


def save_snapshot(collection, metadata, directory):
    """Save a new immutable version, then atomically advance its latest pointer."""
    directory.mkdir(parents=True, exist_ok=True)
    snapshot_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    with tempfile.TemporaryDirectory(prefix=".pending-", dir=directory) as temporary_name:
        temporary = Path(temporary_name)
        snapshot = temporary / "snapshot"
        snapshot.mkdir()
        write_json(snapshot / "geometry.geojson", collection)
        metadata = {**metadata, "format_version": 1, "crs": "EPSG:4326", "snapshot_id": snapshot_id,
                    "retrieved_at_utc": datetime.now(timezone.utc).isoformat(),
                    "sha256": file_sha256(snapshot / "geometry.geojson"), "feature_count": len(collection["features"])}
        write_json(snapshot / "metadata.json", metadata)
        snapshot.rename(directory / snapshot_id)
        write_json(temporary / "latest.json", {"snapshot_id": snapshot_id})
        (temporary / "latest.json").replace(directory / "latest.json")
    return collection, metadata


def load_snapshot(kind, root=DEFAULT_HISTORY, taxkey=None):
    directory = snapshot_directory(root, kind, taxkey)
    pointer = json.loads((directory / "latest.json").read_text(encoding="utf-8"))
    snapshot_id = pointer.get("snapshot_id") if isinstance(pointer, dict) else None
    if not isinstance(snapshot_id, str) or not re.fullmatch(r"[0-9]{8}T[0-9]{12}Z", snapshot_id):
        raise ValueError("Invalid history snapshot pointer")
    snapshot = directory / snapshot_id
    metadata = json.loads((snapshot / "metadata.json").read_text(encoding="utf-8"))
    path = snapshot / "geometry.geojson"
    expected_url = ARCHIVE_URL if kind == "archive" else PARCEL_LAYER
    if not isinstance(metadata, dict) or (
        metadata.get("format_version"), metadata.get("kind"), metadata.get("snapshot_id"),
        metadata.get("crs"), metadata.get("source_url"), metadata.get("sha256")
    ) != (1, kind, snapshot_id, "EPSG:4326", expected_url, file_sha256(path)):
        raise ValueError("History geometry does not match its source audit")
    collection = json.loads(path.read_text(encoding="utf-8"))
    if kind == "archive":
        index_archive(collection)
        if (metadata.get("map_year"), metadata.get("city_id"), metadata.get("license_url")) != (ARCHIVE_YEAR, ARCHIVE_CITY_ID, ARCHIVE_LICENSE):
            raise ValueError("Historical source vintage or license does not match")
    else:
        validate_parcels(collection, taxkey)
        if metadata.get("taxkey") != normalize_taxkey(taxkey):
            raise ValueError("Parcel audit belongs to another taxkey")
    if len(collection["features"]) != metadata.get("feature_count"):
        raise ValueError("History feature count disagrees with its audit")
    return collection, metadata


def download_archive(root=DEFAULT_HISTORY, refresh=False, fetch=request_json):
    directory = snapshot_directory(root, "archive")
    if (directory / "latest.json").exists() and not refresh:
        return load_snapshot("archive", root)
    collection = fetch(ARCHIVE_URL)
    indexed = index_archive(collection)
    if len(indexed) != ARCHIVE_COUNT:
        raise ValueError("The Milwaukee archive feature count changed; review before using the new map")
    return save_snapshot(collection, {
        "kind": "archive", "source_url": ARCHIVE_URL, "source_page": ARCHIVE_PAGE,
        "publisher": "Mapping Inequality, University of Richmond Digital Scholarship Lab",
        "attribution": "Robert K. Nelson, LaDale Winling, et al., Mapping Inequality: Redlining in New Deal America",
        "map_year": ARCHIVE_YEAR, "city_id": ARCHIVE_CITY_ID,
        "license": "CC BY-NC 2.5", "license_url": ARCHIVE_LICENSE,
        "geometry_note": "Source polygons preserved without repair or simplification; historical lines are approximate.",
    }, directory)


def download_parcel(taxkey, root=DEFAULT_HISTORY, refresh=False, fetch=request_json):
    taxkey = normalize_taxkey(taxkey)
    directory = snapshot_directory(root, "parcel", taxkey)
    if (directory / "latest.json").exists() and not refresh:
        return load_snapshot("parcel", root, taxkey)
    parameters = {"where": f"TAXKEY = '{taxkey}'"}
    ids_url = PARCEL_LAYER + "/query?" + urlencode({**parameters, "f": "json", "returnIdsOnly": "true"})
    ids_response = fetch(ids_url)
    if "objectIds" not in ids_response:
        raise ValueError("The parcel service omitted its object-ID result")
    ids = ids_response["objectIds"]
    if ids is None:
        ids = []
    if not isinstance(ids, list) or any(type(value) is not int for value in ids) or len(set(ids)) != len(ids):
        raise ValueError("The parcel service did not return valid matching object IDs")
    query_url = PARCEL_LAYER + "/query?" + urlencode({**parameters, "f": "geojson", "outSR": 4326,
        "outFields": "TAXKEY,OBJECTID,GIS_DATETIME", "returnGeometry": "true"})
    collection = fetch(query_url)
    features = validate_parcels(collection, taxkey)
    if set(ids) != {feature["properties"]["OBJECTID"] for feature in features}:
        raise ValueError("The parcel geometry response is incomplete or changed during acquisition")
    return save_snapshot(collection, {
        "kind": "parcel", "taxkey": taxkey, "source_url": PARCEL_LAYER,
        "query_url": query_url, "ids_url": ids_url, "publisher": "Milwaukee DOA.ITMD.GIS",
        "source_geometry_timestamps": [feature["properties"].get("GIS_DATETIME") for feature in features],
        "geometry_note": "Exact taxkey query, longitude/latitude polygons; timestamps are source field values in Unix milliseconds.",
    }, directory)
