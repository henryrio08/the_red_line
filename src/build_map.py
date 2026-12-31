"""Render the audited county lending map as an interactive HTML report."""

import argparse
import copy
import html
import json
import tempfile
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from string import Template

import folium

from hmda import COHORT_ID, COUNTY, DEFAULT_OUTPUT_DIR, PROJECT_ROOT, YEAR, check_output_paths, decision_summary, file_sha256, has_usable_tract, write_json
from join_boundaries import JOINED_NAME, JOIN_AUDIT_NAME, counter_from_summary

DEFAULT_REPORTS = PROJECT_ROOT / "reports"
MAP_NAME = "lending_map_2024.html"
COLORS = ["#f2eef9", "#d7c6e8", "#b39bd0", "#8866b3", "#58388b"]
STATUS_LABELS = {"enough_data": "Rate displayed", "low_count": "Low count", "no_eligible_decisions": "No eligible decisions reported"}


def validate_map_inputs(collection, audit):
    if not isinstance(audit, dict) or (
        audit.get("format_version"), audit.get("cohort_id"), audit.get("year"), audit.get("county_code"), audit.get("boundary_joined")
    ) != (1, COHORT_ID, YEAR, COUNTY, True):
        raise ValueError("Expected an audited 2024 Milwaukee boundary join")
    minimum = audit.get("minimum_display_decisions")
    if type(minimum) is not int or minimum < 1:
        raise ValueError("Invalid map display threshold")
    features = collection.get("features")
    if collection.get("type") != "FeatureCollection" or not isinstance(features, list) or not features:
        raise ValueError("The map needs a nonempty GeoJSON FeatureCollection")
    seen = set()
    counts = Counter()
    statuses = Counter()
    for feature in features:
        properties = feature.get("properties") or {}
        geoid = properties.get("geoid", "")
        if not isinstance(geoid, str) or not has_usable_tract(geoid) or geoid in seen:
            raise ValueError("Invalid or repeated map tract identifier")
        seen.add(geoid)
        if properties.get("year") != YEAR or properties.get("cohort_id") != COHORT_ID:
            raise ValueError("Mixed years or cohorts in map features")
        summary = {key: properties.get(key) for key in ("n_originated", "n_approved_not_accepted", "n_denied", "n_decisions", "denial_rate")}
        feature_counts = counter_from_summary(summary)
        counts.update(feature_counts)
        status = ("no_eligible_decisions" if summary["n_decisions"] == 0
                  else "enough_data" if summary["n_decisions"] >= minimum else "low_count")
        expected_rate = summary["denial_rate"] if status == "enough_data" else None
        if properties.get("display_status") != status or properties.get("display_denial_rate") != expected_rate:
            raise ValueError("Map display fields disagree with the counts or threshold")
        if (feature.get("geometry") or {}).get("type") not in {"Polygon", "MultiPolygon"}:
            raise ValueError("Map features must have polygon geometry")
        statuses[status] += 1
    if len(features) != audit.get("boundary_count") or dict(statuses) != audit.get("display_status_counts"):
        raise ValueError("Map feature counts disagree with the join audit")
    if decision_summary(counts) != audit.get("mapped_summary"):
        raise ValueError("Mapped outcome counts disagree with the join audit")
    unlocated = counter_from_summary(audit.get("unlocated_summary"))
    unmatched = counter_from_summary(audit.get("unmatched_summary"))
    if decision_summary(counts + unlocated + unmatched) != audit.get("county_summary"):
        raise ValueError("Map coverage does not reconcile to county totals")


def style_feature(feature):
    properties = feature["properties"]
    status = properties["display_status"]
    if status == "enough_data":
        rate = properties["display_denial_rate"]
        bucket = sum(rate >= threshold for threshold in (0.05, 0.10, 0.15, 0.20))
        return {"fillColor": COLORS[bucket], "color": "#675f72", "weight": 0.7, "fillOpacity": 0.84}
    return {"fillColor": "#c7cdd5" if status == "low_count" else "#fafaf7",
            "color": "#818894", "weight": 0.65, "fillOpacity": 0.70, "dashArray": "3 3"}


def geometry_points(coordinates):
    if coordinates and isinstance(coordinates[0], (int, float)):
        yield coordinates[:2]
    else:
        for part in coordinates:
            yield from geometry_points(part)


def build(joined_path, audit_path, output_dir):
    targets = [output_dir / MAP_NAME, output_dir / "lending_map_2024.metadata.json"]
    check_output_paths([joined_path, audit_path], targets)
    audit = json.loads(audit_path.read_text(encoding="utf-8"))
    if not isinstance(audit, dict) or audit.get("joined_geojson_sha256") != file_sha256(joined_path):
        raise ValueError("Joined geography does not match its audit; rerun join_boundaries.py")
    collection = json.loads(joined_path.read_text(encoding="utf-8"))
    validate_map_inputs(collection, audit)
    minimum = audit["minimum_display_decisions"]
    display = copy.deepcopy(collection)
    table_rows = []
    for feature in display["features"]:
        properties = feature["properties"]
        properties["name"] = html.escape(str(properties.get("name", properties["geoid"])))
        rate = properties["display_denial_rate"]
        properties["rate_label"] = (f"{rate:.2%}" if rate is not None else
                                    f"Not displayed (fewer than {minimum} decisions)" if properties["display_status"] == "low_count"
                                    else "No eligible decisions reported")
        properties["status_label"] = STATUS_LABELS[properties["display_status"]]
        # The browser report uses the display rate, not the low-count analytical rate.
        properties.pop("denial_rate", None)
        table_rate = f"{rate:.2%}" if rate is not None else "Not shown" if properties["display_status"] == "low_count" else "No decisions"
        table_rows.append(f'<tr><th scope="row">{properties["geoid"]}<small>{properties["name"]}</small></th>'
                          f'<td>{properties["n_decisions"]:,}</td><td>{properties["n_denied"]:,}</td><td>{table_rate}</td>'
                          f'<td>{properties["status_label"]}</td></tr>')

    map_view = folium.Map(location=[43.03, -87.97], zoom_start=11, tiles=None, control_scale=True, scroll_wheel_zoom=False)
    map_view.get_root().header.add_child(folium.Element("<title>The Red Line | Milwaukee lending, 2024</title>"))
    map_view.get_root().script.add_child(folium.Element(
        f"document.getElementById('{map_view.get_name()}').setAttribute('role', 'region');"
        f"document.getElementById('{map_view.get_name()}').setAttribute('aria-label', 'Interactive map of Milwaukee County mortgage denial rates');"
    ))
    folium.GeoJson(
        display, name="2024 lending outcomes", style_function=style_feature,
        highlight_function=lambda _: {"weight": 2.5, "color": "#291a37", "fillOpacity": 0.95},
        tooltip=folium.GeoJsonTooltip(fields=["name", "n_decisions", "rate_label"], aliases=["Tract", "Decisions", "Denial rate"], localize=True, sticky=False),
        popup=folium.GeoJsonPopup(fields=["name", "geoid", "n_originated", "n_approved_not_accepted", "n_denied", "n_decisions", "rate_label", "status_label"],
                                 aliases=["Tract", "Tract ID", "Originated", "Approved, not accepted", "Denied", "Decisions", "Denial rate", "Display"], localize=True),
    ).add_to(map_view)
    land_features = [feature for feature in display["features"] if (feature["properties"].get("land_area") or 0) > 0]
    points = [point for feature in (land_features or display["features"]) for point in geometry_points(feature["geometry"]["coordinates"])]
    if not points:
        raise ValueError("The map has no geographic coordinates")
    bounds = [[min(point[1] for point in points), min(point[0] for point in points)],
              [max(point[1] for point in points), max(point[0] for point in points)]]
    map_view.fit_bounds(bounds)
    county = audit["county_summary"]
    statuses = audit["display_status_counts"]
    legend = "".join(f'<span class="legend-row"><i style="background:{color}"></i>{label}</span>'
                     for color, label in zip(COLORS, ["Below 5%", "5% to below 10%", "10% to below 15%", "15% to below 20%", "20% and above"]))
    panel = Template((PROJECT_ROOT / "templates/map_panel.html").read_text(encoding="utf-8")).substitute(
        map_id=map_view.get_name(), map_bounds=json.dumps(bounds),
        controls_script=(PROJECT_ROOT / "templates/lending_map.js").read_text(encoding="utf-8"),
        decisions=f"{county['n_decisions']:,}", denied=f"{county['n_denied']:,}",
        county_rate=f"{county['denial_rate']:.2%}" if county['denial_rate'] is not None else "N/A",
        mapped=f"{audit['mapped_summary']['n_decisions']:,}",
        unlocated=f"{audit['unlocated_summary']['n_decisions']:,}",
        unmatched=f"{audit['unmatched_summary']['n_decisions']:,}",
        threshold=minimum, displayed=statuses.get("enough_data", 0), low=statuses.get("low_count", 0),
        none=statuses.get("no_eligible_decisions", 0), total=audit["boundary_count"], legend=legend,
        table_rows="".join(table_rows),
    )
    map_view.get_root().html.add_child(folium.Element(panel), index=0)
    output_dir.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".map-", dir=output_dir) as directory:
        temporary = Path(directory)
        report = temporary / MAP_NAME
        report.write_text(map_view.get_root().render(), encoding="utf-8")
        metadata = {"format_version": 1, "cohort_id": COHORT_ID, "county_code": COUNTY, "year": YEAR,
                    "joined_geojson_sha256": audit["joined_geojson_sha256"], "html_sha256": file_sha256(report),
                    "folium_version": folium.__version__, "minimum_display_decisions": minimum,
                    "generated_at_utc": datetime.now(timezone.utc).isoformat(), "published": False}
        write_json(temporary / targets[1].name, metadata)
        report.replace(targets[0])
        (temporary / targets[1].name).replace(targets[1])
    return targets[0]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--joined", type=Path, default=DEFAULT_OUTPUT_DIR / JOINED_NAME)
    parser.add_argument("--audit", type=Path, default=DEFAULT_OUTPUT_DIR / JOIN_AUDIT_NAME)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_REPORTS)
    args = parser.parse_args()
    try:
        result = build(args.joined, args.audit, args.output_dir)
    except (OSError, ValueError) as error:
        parser.exit(1, f"Could not build the map: {error}\n")
    print(f"Created {result}")
    print("Open the HTML file in a browser. Internet access loads map libraries; the checked tract geometry is embedded.")


if __name__ == "__main__":
    main()
