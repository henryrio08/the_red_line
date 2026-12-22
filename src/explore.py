"""Inspect the HMDA CSV and summarize its recorded lending decisions."""

import argparse
import csv
from collections import Counter
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CSV = PROJECT_ROOT / "data" / "raw" / "hmda_2024_milwaukee.csv"
REQUIRED_COLUMNS = {"action_taken", "loan_purpose", "occupancy_type"}
DECISION_ACTIONS = {"1", "2", "3"}
ACTION_LABELS = {
    "1": "Originated",
    "2": "Approved, not accepted",
    "3": "Denied",
    "4": "Withdrawn",
    "5": "Closed as incomplete",
    "6": "Purchased",
    "7": "Preapproval denied",
    "8": "Preapproval approved, not accepted",
}


def print_decision_summary(title, counts):
    """Show the same denominator and rate calculation for a set of records."""
    decisions = sum(counts[action] for action in DECISION_ACTIONS)
    denied = counts["3"]

    print(f"\n{title}")
    print(f"Decisions: {decisions:,}")
    print(f"Denied: {denied:,}")
    if decisions > 0:
        print(f"Denial rate: {denied / decisions:.2%}")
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
            missing = REQUIRED_COLUMNS - set(columns)
            if missing:
                raise ValueError(f"Missing required columns: {', '.join(sorted(missing))}")

            for row in reader:
                if None in row or any(value is None for value in row.values()):
                    raise ValueError(f"Unexpected number of CSV fields near line {reader.line_num}")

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
