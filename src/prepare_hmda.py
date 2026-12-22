"""Select the fixed home-purchase cohort and record every filtering step."""

import argparse
import csv
import tempfile
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

from hmda import (
    COHORT_AUDIT_NAME,
    COHORT_CSV_NAME,
    COHORT_FILTERS,
    COHORT_ID,
    COHORT_REQUIRED_COLUMNS,
    COUNTY,
    DEFAULT_CSV,
    DEFAULT_OUTPUT_DIR,
    YEAR,
    check_columns,
    check_output_paths,
    check_row,
    decision_summary,
    file_sha256,
    has_usable_tract,
    write_json,
)


def prepare(source, output_dir):
    """Write selected rows and an audit, leaving the original CSV unchanged."""
    cohort_path = output_dir / COHORT_CSV_NAME
    audit_path = output_dir / COHORT_AUDIT_NAME
    check_output_paths([source], [cohort_path, audit_path])
    source_digest = file_sha256(source)
    output_dir.mkdir(parents=True, exist_ok=True)
    raw_rows = 0
    passed = Counter()
    excluded_values = {name: Counter() for name, _, _ in COHORT_FILTERS}
    selected_actions = Counter()
    unlocated_actions = Counter()

    # Finish validation in a temporary folder before replacing previous outputs.
    with tempfile.TemporaryDirectory(prefix=".prepare-", dir=output_dir) as directory:
        temporary = Path(directory)
        temporary_csv = temporary / COHORT_CSV_NAME
        with source.open(newline="", encoding="utf-8-sig") as file:
            reader = csv.DictReader(file)
            check_columns(reader.fieldnames, COHORT_REQUIRED_COLUMNS)
            with temporary_csv.open("w", newline="", encoding="utf-8") as output:
                writer = csv.DictWriter(output, fieldnames=reader.fieldnames, lineterminator="\n")
                writer.writeheader()
                for row in reader:
                    check_row(row, reader.line_num)
                    raw_rows += 1
                    for name, field, allowed in COHORT_FILTERS:
                        if row[field] not in allowed:
                            excluded_values[name][row[field]] += 1
                            break
                        passed[name] += 1
                    else:
                        # A for/else runs the else only if no filter hit break.
                        writer.writerow(row)
                        selected_actions[row["action_taken"]] += 1
                        if not has_usable_tract(row["census_tract"]):
                            unlocated_actions[row["action_taken"]] += 1

        if file_sha256(source) != source_digest:
            raise ValueError("The source CSV changed while it was being read; run again")
        stages = []
        previous = raw_rows
        for name, field, allowed in COHORT_FILTERS:
            stages.append({
                "name": name,
                "field": field,
                "allowed_values": sorted(allowed),
                "before": previous,
                "remaining": passed[name],
                "removed": previous - passed[name],
                "excluded_values": dict(excluded_values[name]),
            })
            previous = passed[name]

        summary = decision_summary(selected_actions)
        audit = {
            "format_version": 1,
            "cohort_id": COHORT_ID,
            "year": YEAR,
            "county_code": COUNTY,
            "created_at_utc": datetime.now(timezone.utc).isoformat(),
            "source_filename": source.name,
            "source_sha256": source_digest,
            "cohort_filename": COHORT_CSV_NAME,
            "cohort_sha256": file_sha256(temporary_csv),
            "source_column_count": len(reader.fieldnames),
            "raw_rows": raw_rows,
            "selected_rows": summary["n_decisions"],
            "filters": stages,
            "county_summary": summary,
            "unlocated_summary": decision_summary(unlocated_actions),
            "boundary_joined": False,
        }
        temporary_audit = temporary / COHORT_AUDIT_NAME
        write_json(temporary_audit, audit)
        temporary_csv.replace(cohort_path)
        temporary_audit.replace(audit_path)
    return audit


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--csv", type=Path, default=DEFAULT_CSV)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT_DIR)
    args = parser.parse_args()
    try:
        audit = prepare(args.csv, args.output_dir)
    except (OSError, UnicodeError, csv.Error, ValueError) as error:
        parser.exit(1, f"Could not prepare the cohort: {error}\n")
    print(f"Source records: {audit['raw_rows']:,}")
    for stage in audit["filters"]:
        print(f"{stage['name']}: {stage['remaining']:,} remain ({stage['removed']:,} removed)")
    summary = audit["county_summary"]
    print(f"Selected decisions: {summary['n_decisions']:,}")
    print(f"Denied: {summary['n_denied']:,}")
    rate = summary["denial_rate"]
    print(f"Denial rate: {rate:.2%}" if rate is not None else "Denial rate: N/A")
    print(f"Without a usable tract: {audit['unlocated_summary']['n_decisions']:,}")
    print(f"Outputs: {args.output_dir / COHORT_CSV_NAME}, {args.output_dir / COHORT_AUDIT_NAME}")


if __name__ == "__main__":
    main()
