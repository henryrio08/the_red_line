"""Intersect modern parcels with archival areas and render deterministic, cited history cards."""

import html
import json
from urllib.parse import quote, urlparse

import pyproj
import shapely
from pyproj import Transformer
from shapely.ops import transform, unary_union

from history_sources import (ARCHIVE_CITY_ID, ARCHIVE_LICENSE, ARCHIVE_PAGE, ARCHIVE_YEAR, DEFAULT_HISTORY,
                             index_archive, load_snapshot, polygon_geometry, snapshot_directory, validate_parcels)
from hmda import PROJECT_ROOT, file_sha256
from property_sources import normalize_taxkey


DEFAULT_CONTEXT = PROJECT_ROOT / "content/history_context.json"
AREA_CRS = "EPSG:26916"
BOUNDARY_REVIEW_METERS = 25


def load_context(path=DEFAULT_CONTEXT):
    """Keep historical prose editable as data, with required citations and a fixed map vintage."""
    context = json.loads(path.read_text(encoding="utf-8"))
    if (context.get("format_version"), context.get("map_year"), context.get("city_id")) != (1, ARCHIVE_YEAR, ARCHIVE_CITY_ID):
        raise ValueError("Historical text and geometry use different source definitions")
    if set(context.get("grade_labels", {})) != {"A", "B", "C", "D"}:
        raise ValueError("The historical grade labels are incomplete")
    cards = [context["system_card"], context["city_card"], *context["area_cards"].values()]
    for card in cards:
        if any(not isinstance(card.get(field), str) or not card[field].strip() for field in ("scope", "title", "body")):
            raise ValueError("Historical cards require a scope, title, and sourced text")
        if not isinstance(card.get("sources"), list) or not card["sources"]:
            raise ValueError("Historical cards require citations")
        for source in card["sources"]:
            if not isinstance(source.get("title"), str) or urlparse(source.get("url", "")).scheme != "https":
                raise ValueError("Historical citations require titles and HTTPS links")
    return context


def intersect_areas(parcels, archive, taxkey):
    """Calculate all area shares, union coverage, and source overlaps in a local metric CRS."""
    features = validate_parcels(parcels, taxkey)
    if len(features) != 1:
        return {"status": "parcel_not_found" if not features else "ambiguous_parcel", "parcel_matches": len(features), "areas": []}
    indexed = index_archive(archive)
    projection = Transformer.from_crs("EPSG:4326", AREA_CRS, always_xy=True)
    parcel = transform(projection.transform, polygon_geometry(features[0]["geometry"]))
    if not parcel.is_valid or parcel.area <= 0:
        raise ValueError("Projected parcel geometry is invalid")
    intersections, areas, distances = [], [], []
    for feature in indexed.values():
        historical = transform(projection.transform, polygon_geometry(feature["geometry"]))
        if not historical.is_valid:
            raise ValueError("Projected archival geometry is invalid")
        distances.append(parcel.distance(historical.boundary))
        overlap = parcel.intersection(historical)
        if overlap.area > 0:
            properties = feature["properties"]
            intersections.append(overlap)
            areas.append({"area_id": properties["area_id"], "label": properties["label"],
                          "grade": properties["grade"], "parcel_share": min(1.0, overlap.area / parcel.area)})
    covered_area = unary_union(intersections).area if intersections else 0.0
    covered_share = min(1.0, max(0.0, covered_area / parcel.area))
    overlapping_share = max(0.0, (sum(part.area for part in intersections) - covered_area) / parcel.area)
    status = ("source_overlap" if overlapping_share > 1e-6 else "outside_coverage" if not areas
              else "multiple_areas" if len(areas) > 1 else "partial_coverage" if covered_share < 1 - 1e-6 else "mapped")
    return {
        "status": status, "parcel_matches": 1, "areas": sorted(areas, key=lambda area: (-area["parcel_share"], area["area_id"])),
        "parcel_area_m2": parcel.area, "covered_share": covered_share, "uncovered_share": 1 - covered_share,
        "overlapping_share": overlapping_share, "nearest_boundary_m": min(distances),
        "boundary_review": min(distances) <= BOUNDARY_REVIEW_METERS, "area_crs": AREA_CRS,
        "method": "Full polygon intersections; coverage uses the union, preserving overlapping archival areas and uncovered land.",
        "review_buffer_m": BOUNDARY_REVIEW_METERS,
        "review_note": "The buffer flags a close boundary for review; it is not a measured estimate of archival map accuracy.",
        "software": {"shapely": shapely.__version__, "pyproj": pyproj.__version__},
    }


def share_label(share):
    if 0 < share < .001:
        return "less than 0.1%"
    if .999 < share < 1:
        return "more than 99.9%"
    return f"{share:.1%}"


def build_history(taxkey, root=DEFAULT_HISTORY, context_path=DEFAULT_CONTEXT):
    """Use only prepared local geography; absent data and unmapped places remain distinct."""
    taxkey = normalize_taxkey(taxkey)
    context = load_context(context_path)
    ready = all((snapshot_directory(root, kind, taxkey) / "latest.json").exists() for kind in ("archive", "parcel"))
    source_audits = {}
    if ready:
        archive, archive_meta = load_snapshot("archive", root)
        parcels, parcel_meta = load_snapshot("parcel", root, taxkey)
        result = intersect_areas(parcels, archive, taxkey)
        source_audits = {"archive": archive_meta, "parcel": parcel_meta}
    else:
        result = {"status": "not_prepared", "areas": []}
    status = result["status"]
    titles = {"not_prepared": "Geographic history is not prepared for this report",
              "parcel_not_found": "No matching parcel geometry was returned",
              "ambiguous_parcel": "The parcel location needs review",
              "outside_coverage": "Outside this map's digitized areas",
              "mapped": "A match on the 1937 map", "partial_coverage": "Part of this parcel is mapped",
              "multiple_areas": "This parcel crosses historical areas", "source_overlap": "Overlapping historical boundaries need review"}
    body = {
        "not_prepared": "A parcel-to-map match is unavailable in this report. The sourced city-wide context below remains useful, but no historical grade has been assigned to this property.",
        "parcel_not_found": "The city geometry source has no matching feature for this taxkey in the prepared snapshot. A historical area cannot be assigned from an address alone.",
        "ambiguous_parcel": "The city geometry query returned multiple features for this taxkey. This report leaves the geographic match unresolved instead of choosing one.",
        "outside_coverage": "The modern parcel footprint does not overlap the digitized areas of Milwaukee's 1937 map. This is a limit of this map's coverage, not evidence that the location was unaffected by discrimination.",
    }.get(status, "The modern parcel footprint overlaps the following digitized historical areas. Shares are approximate portions of the parcel, not portions of residents or individual loan decisions.")
    items = []
    for area in result["areas"]:
        grade = area["grade"]
        category = f'grade {grade}, "{context["grade_labels"][grade]}"' if grade else f'nonresidential category "{area["label"]}"'
        items.append(f'{area["label"]}: {category}; {share_label(area["parcel_share"])} of the parcel footprint.')
    if "uncovered_share" in result:
        items.append(f'Outside digitized areas: {share_label(result["uncovered_share"])} of the parcel footprint.')
    if status == "source_overlap":
        items.append("Some archival polygons overlap each other here. Individual area shares may add above the union coverage; no single grade is selected.")
    if result.get("boundary_review"):
        items.append("This parcel is within 25 metres of a digitized boundary. Review the original map; the distance is a review flag, not a statement of map accuracy.")
    match_card = {"scope": "Parcel geography · Milwaukee 1937", "title": titles[status], "body": body, "items": items,
                  "sources": [{"title": "Mapping Inequality, Milwaukee source map and data", "url": ARCHIVE_PAGE},
                              {"title": "Spatial data: CC BY-NC 2.5", "url": ARCHIVE_LICENSE}]}
    for area in result["areas"]:
        if area["grade"] is not None:
            match_card["sources"].append({"title": f'{area["label"]} archival area record',
                "url": "https://dsl.richmond.edu/panorama/redlining/map/WI/MilwaukeeCo/area_descriptions/" + quote(area["label"], safe="")})
    cards = [match_card]
    for area in result["areas"]:
        curated = context["area_cards"].get(str(area["area_id"]))
        if curated:
            if (curated.get("area_label"), curated.get("grade")) != (area["label"], area["grade"]):
                raise ValueError("Curated area history no longer matches the archived area identity")
            cards.append({**curated, "scope": f'{curated["scope"]} · {share_label(area["parcel_share"])} parcel overlap'})
    cards.extend([context["system_card"], context["city_card"]])
    return {"format_version": 1, "taxkey": taxkey, "status": status, "map_year": ARCHIVE_YEAR, "match": result,
            "sources": source_audits, "content_sha256": file_sha256(context_path), "content_checked_on": context["checked_on"], "cards": cards}


def render_cards(history):
    """Escape all narrative text and citation attributes before inserting report markup."""
    rendered = []
    for card in history["cards"]:
        items = "".join(f"<li>{html.escape(item)}</li>" for item in card.get("items", []))
        citations = "".join(f'<li><a href="{html.escape(source["url"], quote=True)}">{html.escape(source["title"])}</a></li>'
                            for source in card["sources"])
        rendered.append(f'<article class="history-card"><p class="eyebrow">{html.escape(card["scope"])}</p>'
                        f'<h3>{html.escape(card["title"])}</h3><p>{html.escape(card["body"])}</p>'
                        + (f'<ul class="history-matches">{items}</ul>' if items else "")
                        + f'<ul class="history-citations" aria-label="Sources">{citations}</ul></article>')
    return "".join(rendered)
