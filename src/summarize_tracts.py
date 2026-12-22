"""Aggregate the prepared cohort by tract, retaining county and unlocated totals."""

import argparse
import csv
import json
import tempfile
from collections import Counter, defaultdict
from pathlib import Path

from hmda import (
    COHORT_AUDIT_NAME, COHORT_CSV_NAME, COHORT_ID, COHORT_REQUIRED_COLUMNS,
    COUNTY, DEFAULT_OUTPUT_DIR, YEAR, check_columns, check_output_paths,
    check_row, decision_summary, file_sha256, has_usable_tract,
    is_cohort_member, write_json,
)

SUMMARY_CSV_NAME = "tract_summary_2024.csv"
SUMMARY_JSON_NAME = "tract_summary_2024.json"
SUMMARY_COLUMNS = [
    "geoid", "year", "cohort_id", "n_originated", "n_approved_not_accepted",
    "n_denied", "n_decisions", "denial_rate", "display_denial_rate", "display_status",
]


def summarize(source, audit_path, output_dir, minimum=20):
    """Create observed-tract summaries; boundary matching is a separate step."""
    if minimum < 1:
        raise ValueError("The minimum decision count must be at least 1")
    csv_path = output_dir / SUMMARY_CSV_NAME
    json_path = output_dir / SUMMARY_JSON_NAME
    check_output_paths([source, audit_path], [csv_path, json_path])
    audit = json.loads(audit_path.read_text(encoding="utf-8"))
    if not isinstance(audit, dict) or (
        audit.get("format_version"), audit.get("cohort_id"),
        audit.get("year"), audit.get("county_code")
    ) != (1, COHORT_ID, YEAR, COUNTY):
        raise ValueError("The preparation audit has an unexpected format or cohort")
    digest = file_sha256(source)
    if digest != audit.get("cohort_sha256"):
        raise ValueError("The cohort CSV does not match its preparation audit; prepare it again")

    county_counts = Counter()
    unlocated_counts = Counter()
    tract_counts = defaultdict(Counter)
    with source.open(newline="", encoding="utf-8-sig") as file:
        reader = csv.DictReader(file)
        check_columns(reader.fieldnames, COHORT_REQUIRED_COLUMNS)
        for row in reader:
            check_row(row, reader.line_num)
            if not is_cohort_member(row):
                raise ValueError(f"Record near line {reader.line_num} is outside the stated cohort")
            action = row["action_taken"]
            county_counts[action] += 1
            if has_usable_tract(row["census_tract"]):
                tract_counts[row["census_tract"]][action] += 1
            else:
                unlocated_counts[action] += 1

    if file_sha256(source) != digest:
        raise ValueError("The cohort CSV changed while it was being read; run again")
    county = decision_summary(county_counts)
    unlocated = decision_summary(unlocated_counts)
    if (
        county != audit.get("county_summary")
        or unlocated != audit.get("unlocated_summary")
        or county["n_decisions"] != audit.get("selected_rows")
    ):
        raise ValueError("The cohort totals disagree with the preparation audit")

    located_counts = Counter()
    rows = []
    for geoid, counts in sorted(tract_counts.items()):
        located_counts.update(counts)
        summary = decision_summary(counts)
        enough_data = summary["n_decisions"] >= minimum
        rows.append({
            "geoid": geoid, "year": YEAR, "cohort_id": COHORT_ID, **summary,
            "display_denial_rate": summary["denial_rate"] if enough_data else None,
            "display_status": "enough_data" if enough_data else "low_count",
        })
    for action in ("1", "2", "3"):
        if located_counts[action] + unlocated_counts[action] != county_counts[action]:
            raise ValueError("Tract and unlocated outcome counts do not reconcile")

    metadata = {
        "format_version": 1, "cohort_id": COHORT_ID, "year": YEAR, "county_code": COUNTY,
        "cohort_sha256": digest, "minimum_display_decisions": minimum,
        "county_summary": county, "located_summary": decision_summary(located_counts),
        "unlocated_summary": unlocated,
        "observed_tract_count": len(rows),
        "displayed_tract_count": sum(row["display_status"] == "enough_data" for row in rows),
        "low_count_tract_count": sum(row["display_status"] == "low_count" for row in rows),
        "tract_counts_at_thresholds": {
            str(threshold): sum(row["n_decisions"] >= threshold for row in rows)
            for threshold in (10, 20, 30)
        },
        "boundary_joined": False,
        "coverage_note": "Only observed, syntactically usable tract IDs are included. "
                         "Missing rows do not establish zero applications. Boundary matching is pending.",
    }
    output_dir.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".summarize-", dir=output_dir) as directory:
        temporary = Path(directory)
        with (temporary / SUMMARY_CSV_NAME).open("w", newline="", encoding="utf-8") as file:
            writer = csv.DictWriter(file, fieldnames=SUMMARY_COLUMNS, lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
        metadata["summary_csv_sha256"] = file_sha256(temporary / SUMMARY_CSV_NAME)
        write_json(temporary / SUMMARY_JSON_NAME, metadata)
        (temporary / SUMMARY_CSV_NAME).replace(csv_path)
        (temporary / SUMMARY_JSON_NAME).replace(json_path)
    return metadata


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cohort", type=Path, default=DEFAULT_OUTPUT_DIR / COHORT_CSV_NAME)
    parser.add_argument("--audit", type=Path, default=DEFAULT_OUTPUT_DIR / COHORT_AUDIT_NAME)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT_DIR)
    parser.add_argument("--min-decisions", type=int, default=20)
    args = parser.parse_args()
    try:
        metadata = summarize(args.cohort, args.audit, args.output_dir, args.min_decisions)
    except (OSError, UnicodeError, csv.Error, ValueError) as error:
        parser.exit(1, f"Could not summarize tracts: {error}\n")
    print(f"County decisions: {metadata['county_summary']['n_decisions']:,}")
    print(f"Decisions with a usable tract: {metadata['located_summary']['n_decisions']:,}")
    print(f"Decisions without a usable tract: {metadata['unlocated_summary']['n_decisions']:,}")
    print(f"Observed tract IDs: {metadata['observed_tract_count']:,}")
    print(f"Tracts meeting the {args.min_decisions}-decision threshold: {metadata['displayed_tract_count']:,}")
    print("Boundary matching is pending; these are identifiers, not verified map features.")
    print(f"Outputs: {args.output_dir / SUMMARY_CSV_NAME}, {args.output_dir / SUMMARY_JSON_NAME}")


if __name__ == "__main__":
    main()
