"""Describe location and sale/current record differences without changing physical matches."""

import math

import pyproj
import shapely
from pyproj import Transformer
from shapely.ops import transform

from comparison_homes import numeric_value
from history_sources import DEFAULT_HISTORY, PARCEL_LAYER, load_snapshot, polygon_geometry, snapshot_directory, validate_parcels


REVIEW_CRS = "EPSG:26916"
METERS_PER_MILE = 1609.344
RECORD_FIELDS = (
    ("Year built", "Year_Built", "YR_BUILT", 1700, 2100),
    ("Units", "Units", "NR_UNITS", 1, None),
    ("Bedrooms", "Bdrms", "BEDROOMS", 1, None),
    ("Full baths", "Fbath", "BATHS", 1, None),
    ("Half baths", "Hbath", "POWDER_ROOMS", 0, None),
)
REVIEW_QUESTIONS = (
    "Find dated photos, inspection records, or other attributable evidence of interior and exterior condition for both homes near the sale date.",
    "Check repairs and renovations: what changed, when, and which dated records support it? A permit alone does not verify completed work or quality.",
    "Review construction style, layout, maintenance, and amenities separately; matching area and room counts do not establish equivalent condition.",
    "Review location context such as access, lot setting, nearby land uses, and amenities using dated sources. Distance alone does not establish similar location or a neighborhood's quality.",
    "For each note, retain the parcel, observation date, source URL or document reference, relevant sale date, and unresolved questions. This report does not save new observations.",
)


def parcel_location(taxkey, root=DEFAULT_HISTORY):
    """Use a checked single-feature parcel centroid; missing and ambiguous stay distinct."""
    pointer = snapshot_directory(root, "parcel", taxkey) / "latest.json"
    if not pointer.exists():
        return {"status": "not_prepared", "taxkey": taxkey, "point_xy_m": None, "source": None}
    collection, metadata = load_snapshot("parcel", root, taxkey)
    features = validate_parcels(collection, taxkey)
    if len(features) != 1:
        return {"status": "parcel_not_found" if not features else "ambiguous_parcel", "taxkey": taxkey,
                "point_xy_m": None, "source": metadata}
    projection = Transformer.from_crs("EPSG:4326", REVIEW_CRS, always_xy=True)
    polygon = transform(projection.transform, polygon_geometry(features[0]["geometry"]))
    if not polygon.is_valid or not math.isfinite(polygon.area) or polygon.area <= 0:
        raise ValueError("Invalid projected parcel for location review")
    point = polygon.centroid
    if not all(math.isfinite(value) for value in (point.x, point.y)):
        raise ValueError("Invalid parcel center for location review")
    return {"status": "available", "taxkey": taxkey, "point_xy_m": [point.x, point.y], "source": metadata}


def record_checks(sale, property_row):
    """Compare recorded counts/years; agreement or disagreement establishes no condition."""
    checks = []
    for label, sale_field, property_field, minimum, maximum in RECORD_FIELDS:
        sale_raw, current_raw = sale.get(sale_field, ""), property_row.get(property_field, "")
        sold = numeric_value(sale_raw, minimum, maximum, whole=True)
        current = numeric_value(current_raw, minimum, maximum, whole=True)
        status = ("not_comparable" if sold is None or current is None else
                  "same_recorded_value" if sold == current else "different_recorded_values")
        checks.append({"label": label, "sale_field": sale_field, "property_field": property_field,
                       "sale_raw": sale_raw, "current_raw": current_raw, "status": status})
    return checks


def build_review(comparisons, property_meta, sales_meta, root=DEFAULT_HISTORY):
    """Enrich only the displayed list; leave the full comparison result untouched."""
    subject = parcel_location(comparisons["subject_taxkey"], root)
    candidates = []
    for candidate in comparisons["candidate_pool"]:
        if not candidate["displayed"]:
            continue
        location = parcel_location(candidate["taxkey"], root)
        distance = None
        if subject["status"] == location["status"] == "available":
            distance = math.dist(subject["point_xy_m"], location["point_xy_m"])
        checks = record_checks(candidate["sale"], candidate["property"])
        candidates.append({
            "taxkey": candidate["taxkey"], "physical_rank": candidate["rank"], "location": location,
            "distance_m": distance, "distance_miles": distance / METERS_PER_MILE if distance is not None else None,
            "sale_date": candidate["sale_date"], "sale_api_row_id": candidate["sale"]["_id"],
            "sale_style_raw": candidate["sale"]["Style"], "record_checks": checks,
            "record_disagreement_count": sum(check["status"] == "different_recorded_values" for check in checks),
            "unresolved_record_count": sum(check["status"] == "not_comparable" for check in checks),
            "condition_status": "not_established",
        })
    available = sum(candidate["distance_m"] is not None for candidate in candidates)
    return {
        "format_version": 1, "sales_year": comparisons["sales_year"], "subject_taxkey": comparisons["subject_taxkey"],
        "scope": "Subject and displayed physical matches only; no filtering, reranking, or price adjustment.",
        "subject_location": subject, "subject_condition_status": "not_established", "candidates": candidates,
        "displayed_count": len(candidates), "available_distance_count": available,
        "inputs": comparisons["inputs"].copy(),
        "record_sources": {"mprop": property_meta, "sales": sales_meta},
        "distance_method": {"crs": REVIEW_CRS, "meters_per_mile": METERS_PER_MILE,
                            "method": "Euclidean separation of full parcel-polygon centroids in a local metric CRS.",
                            "limits": "Approximate parcel centers, which can lie outside concave/multipart parcels; not buildings, routes, travel times, or neighborhood boundaries."},
        "condition_note": "Condition and renovation quality are not established. Record disagreements can reflect corrections, timing, definitions, or changes; agreement does not verify condition.",
        "questions": list(REVIEW_QUESTIONS),
        "sources": [{"title": "City of Milwaukee MPROP dictionary", "url": "https://city.milwaukee.gov/ImageLibrary/Public/GIS/MMDocumentation/MPROP_Documentation.pdf"},
                    {"title": "Milwaukee DOA.ITMD.GIS parcel geometry", "url": PARCEL_LAYER}],
        "software": {"shapely": shapely.__version__, "pyproj": pyproj.__version__},
    }
