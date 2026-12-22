"""Join audited tract summaries to Census 2020 polygons without losing records."""

import argparse
import csv
import json
import math
import tempfile
from collections import Counter
from pathlib import Path

from download_boundaries import DEFAULT_BOUNDARIES, LAYER_URL, index_boundaries
from hmda import (
    COHORT_ID, COUNTY, DEFAULT_OUTPUT_DIR, YEAR, check_columns,
    check_output_paths, decision_summary, file_sha256, has_usable_tract, write_json,
)
from summarize_tracts import SUMMARY_COLUMNS, SUMMARY_CSV_NAME, SUMMARY_JSON_NAME

JOINED_NAME = "mapped_tracts_2024.geojson"
JOIN_AUDIT_NAME = "boundary_join_2024.json"
COUNT_FIELDS = {"1": "n_originated", "2": "n_approved_not_accepted", "3": "n_denied"}


def counter_from_summary(summary):
    if not isinstance(summary, dict):
        raise ValueError("Expected an outcome summary object")
    counts = Counter()
    for action, key in COUNT_FIELDS.items():
        value = summary.get(key)
        if type(value) is not int or value < 0:
            raise ValueError("Outcome counts must be nonnegative integers")
        counts[action] = value
    if decision_summary(counts) != summary:
        raise ValueError("Outcome summary counts and rates disagree")
    return counts


def parse_summary_row(row, minimum):
    if None in row or any(value is None for value in row.values()):
        raise ValueError("Unexpected number of summary CSV fields")
    geoid = row["geoid"]
    if not has_usable_tract(geoid) or row["year"] != YEAR or row["cohort_id"] != COHORT_ID:
        raise ValueError("A summary row has the wrong geography, year, or cohort")
    counts = Counter({code: int(row[field]) for code, field in COUNT_FIELDS.items()})
    if any(value < 0 for value in counts.values()):
        raise ValueError("Negative outcome counts in tract summary")
    summary = decision_summary(counts)
    if int(row["n_decisions"]) != summary["n_decisions"] or summary["n_decisions"] < 1:
        raise ValueError("Observed tract decision counts do not reconcile")
    if not math.isclose(float(row["denial_rate"]), summary["denial_rate"], abs_tol=1e-12):
        raise ValueError("Tract denial rate disagrees with its counts")
    enough = summary["n_decisions"] >= minimum
    expected_status = "enough_data" if enough else "low_count"
    if row["display_status"] != expected_status:
        raise ValueError("Display status disagrees with the metadata threshold")
    display = row["display_denial_rate"]
    if (not enough and display != "") or (
        enough and (display == "" or not math.isclose(float(display), summary["denial_rate"], abs_tol=1e-12))
    ):
        raise ValueError("Display rate disagrees with the metadata threshold")
    return {"geoid": geoid, "year": YEAR, "cohort_id": COHORT_ID, **summary,
            "display_status": expected_status, "display_denial_rate": summary["denial_rate"] if enough else None}


def join(summary_csv, summary_meta, boundaries_path, boundary_meta, output_dir):
    targets = [output_dir / JOINED_NAME, output_dir / JOIN_AUDIT_NAME]
    inputs = [summary_csv, summary_meta, boundaries_path, boundary_meta]
    check_output_paths(inputs, targets)
    metadata = json.loads(summary_meta.read_text(encoding="utf-8"))
    provenance = json.loads(boundary_meta.read_text(encoding="utf-8"))
    if not isinstance(metadata, dict) or (
        metadata.get("format_version"), metadata.get("cohort_id"), metadata.get("year"), metadata.get("county_code")
    ) != (1, COHORT_ID, YEAR, COUNTY):
        raise ValueError("Unexpected summary metadata or cohort")
    minimum = metadata.get("minimum_display_decisions")
    if type(minimum) is not int or minimum < 1:
        raise ValueError("Invalid summary display threshold")
    if metadata.get("summary_csv_sha256") != file_sha256(summary_csv):
        raise ValueError("Summary CSV does not match metadata; rerun summarize_tracts.py")
    if not isinstance(provenance, dict) or (
        provenance.get("vintage"), provenance.get("county_code"), provenance.get("crs"), provenance.get("layer_url")
    ) != ("2020", COUNTY, "EPSG:4326", LAYER_URL):
        raise ValueError("Unexpected boundary vintage, geography, or coordinate system")
    if provenance.get("sha256") != file_sha256(boundaries_path):
        raise ValueError("Boundary file does not match its source metadata")
    boundaries = index_boundaries(json.loads(boundaries_path.read_text(encoding="utf-8")))
    if len(boundaries) != provenance.get("feature_count"):
        raise ValueError("Boundary count disagrees with its source metadata")

    summaries = {}
    all_counts = Counter()
    with summary_csv.open(newline="", encoding="utf-8-sig") as file:
        reader = csv.DictReader(file)
        check_columns(reader.fieldnames, SUMMARY_COLUMNS)
        for row in reader:
            parsed = parse_summary_row(row, minimum)
            if parsed["geoid"] in summaries:
                raise ValueError(f"Duplicate summary ID: {parsed['geoid']}")
            summaries[parsed["geoid"]] = parsed
            all_counts.update({code: parsed[key] for code, key in COUNT_FIELDS.items()})
    if len(summaries) != metadata.get("observed_tract_count") or decision_summary(all_counts) != metadata.get("located_summary"):
        raise ValueError("Tract rows disagree with summary metadata totals")
    unlocated_counts = counter_from_summary(metadata.get("unlocated_summary"))
    if decision_summary(all_counts + unlocated_counts) != metadata.get("county_summary"):
        raise ValueError("Located and unlocated counts disagree with county totals")

    features = []
    matched_counts = Counter()
    statuses = Counter()
    for geoid, boundary in sorted(boundaries.items()):
        row = summaries.get(geoid)
        if row is None:
            row = {"geoid": geoid, "year": YEAR, "cohort_id": COHORT_ID,
                   **decision_summary(Counter()), "display_denial_rate": None,
                   "display_status": "no_eligible_decisions"}
        else:
            matched_counts.update({code: row[key] for code, key in COUNT_FIELDS.items()})
        statuses[row["display_status"]] += 1
        properties = boundary["properties"]
        features.append({"type": "Feature", "id": geoid, "geometry": boundary["geometry"],
                         "properties": {**row, "name": properties.get("NAME", geoid),
                                        "land_area": properties.get("AREALAND"), "water_area": properties.get("AREAWATER")}})
    unmatched_ids = sorted(set(summaries) - set(boundaries))
    unmatched_counts = Counter()
    for geoid in unmatched_ids:
        unmatched_counts.update({code: summaries[geoid][key] for code, key in COUNT_FIELDS.items()})
    if decision_summary(matched_counts + unmatched_counts + unlocated_counts) != metadata["county_summary"]:
        raise ValueError("Mapped, unmatched, and unlocated counts do not reconcile")
    audit = {
        "format_version": 1, "cohort_id": COHORT_ID, "year": YEAR, "county_code": COUNTY,
        "boundary_joined": True, "boundary_vintage": "2020", "boundary_source": LAYER_URL,
        "summary_csv_sha256": metadata["summary_csv_sha256"], "boundary_sha256": provenance["sha256"],
        "minimum_display_decisions": minimum, "boundary_count": len(boundaries),
        "matched_summary_count": len(summaries) - len(unmatched_ids), "unmatched_summary_geoids": unmatched_ids,
        "display_status_counts": dict(statuses), "county_summary": metadata["county_summary"],
        "mapped_summary": decision_summary(matched_counts), "unmatched_summary": decision_summary(unmatched_counts),
        "unlocated_summary": metadata["unlocated_summary"],
    }
    output_dir.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".join-", dir=output_dir) as directory:
        temporary = Path(directory)
        write_json(temporary / JOINED_NAME, {"type": "FeatureCollection", "features": features})
        audit["joined_geojson_sha256"] = file_sha256(temporary / JOINED_NAME)
        write_json(temporary / JOIN_AUDIT_NAME, audit)
        (temporary / JOINED_NAME).replace(targets[0])
        (temporary / JOIN_AUDIT_NAME).replace(targets[1])
    return audit


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--summary-csv", type=Path, default=DEFAULT_OUTPUT_DIR / SUMMARY_CSV_NAME)
    parser.add_argument("--summary-meta", type=Path, default=DEFAULT_OUTPUT_DIR / SUMMARY_JSON_NAME)
    parser.add_argument("--boundaries", type=Path, default=DEFAULT_BOUNDARIES)
    parser.add_argument("--boundary-meta", type=Path)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT_DIR)
    args = parser.parse_args()
    try:
        audit = join(args.summary_csv, args.summary_meta, args.boundaries,
                     args.boundary_meta or args.boundaries.with_suffix(".metadata.json"), args.output_dir)
    except (OSError, ValueError) as error:
        parser.exit(1, f"Could not join tract boundaries: {error}\n")
    print(f"Matched {audit['matched_summary_count']} observed tract IDs to {audit['boundary_count']} boundaries")
    print(f"Unmatched tract IDs: {len(audit['unmatched_summary_geoids'])}")
    print(f"Display categories: {audit['display_status_counts']}")
    print(f"Mapped decisions: {audit['mapped_summary']['n_decisions']:,}; unlocated: {audit['unlocated_summary']['n_decisions']:,}")


if __name__ == "__main__":
    main()
