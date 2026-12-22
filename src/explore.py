"""Inspect the HMDA CSV and summarize its recorded lending decisions."""

import argparse
import csv
from collections import Counter
from pathlib import Path

from hmda import (
    ACTION_LABELS,
    DECISION_ACTIONS,
    DEFAULT_CSV,
    check_columns,
    check_row,
    decision_summary,
)

REQUIRED_COLUMNS = {"action_taken", "loan_purpose", "occupancy_type"}


def print_decision_summary(title, counts):
    """Show the same denominator and rate calculation for a set of records."""
    summary = decision_summary(counts)

    print(f"\n{title}")
    print(f"Decisions: {summary['n_decisions']:,}")
    print(f"Denied: {summary['n_denied']:,}")
    if summary["denial_rate"] is not None:
        print(f"Denial rate: {summary['denial_rate']:.2%}")
    else:
        print("Denial rate: N/A (no eligible decisions)")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--csv",
        type=Path,
        default=DEFAULT_CSV,
        help="CSV file to inspect; defaults to data/raw/hmda_2024_milwaukee.csv.",
    )
    args = parser.parse_args()

    row_count = 0
    action_counts = Counter()
    purchase_counts = Counter()

    try:
        with args.csv.open(newline="", encoding="utf-8-sig") as file:
            reader = csv.DictReader(file)
            columns = reader.fieldnames or []
            check_columns(columns, REQUIRED_COLUMNS)

            for row in reader:
                check_row(row, reader.line_num)

                row_count += 1
                action = row["action_taken"]
                action_counts[action] += 1
                if (
                    action in DECISION_ACTIONS
                    and row["loan_purpose"] == "1"
                    and row["occupancy_type"] == "1"
                ):
                    purchase_counts[action] += 1
    except (OSError, UnicodeError, csv.Error, ValueError) as error:
        parser.exit(1, f"Could not read {args.csv}: {error}\n")

    print(f"CSV: {args.csv}")
    print(f"Columns ({len(columns)}): {', '.join(columns)}")
    print(f"Total rows: {row_count:,}")
    print("\nAll record outcomes:")
    for action, count in sorted(action_counts.items()):
        label = ACTION_LABELS.get(action, "Unknown action code")
        print(f"{action} — {label}: {count:,}")

    print_decision_summary("All loan purposes: recorded decisions", action_counts)
    print_decision_summary(
        "Principal-residence home purchases: recorded decisions", purchase_counts
    )


if __name__ == "__main__":
    main()
