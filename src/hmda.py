"""Shared definitions and checks for the project's fixed 2024 HMDA cohort."""

import hashlib
import json
from collections import Counter
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CSV = PROJECT_ROOT / "data" / "raw" / "hmda_2024_milwaukee.csv"
DEFAULT_OUTPUT_DIR = PROJECT_ROOT / "data" / "processed"
COHORT_ID = "milwaukee_2024_home_purchase_v1"
YEAR = "2024"
COUNTY = "55079"
COHORT_CSV_NAME = "hmda_2024_milwaukee_cohort.csv"
COHORT_AUDIT_NAME = "hmda_2024_milwaukee_audit.json"
DECISION_ACTIONS = frozenset({"1", "2", "3"})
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

# Each filter has a name, a source column, and the values it accepts.
# Order matters: exclusions are attributed to the first failed filter.
COHORT_FILTERS = (
    ("year", "activity_year", frozenset({YEAR})),
    ("county", "county_code", frozenset({COUNTY})),
    ("decision", "action_taken", DECISION_ACTIONS),
    ("loan_type", "loan_type", frozenset({"1", "2", "3", "4"})),
    ("home_purchase", "loan_purpose", frozenset({"1"})),
    ("principal_residence", "occupancy_type", frozenset({"1"})),
    ("first_lien", "lien_status", frozenset({"1"})),
    ("site_built", "construction_method", frozenset({"1"})),
    ("one_to_four_units", "total_units", frozenset({"1", "2", "3", "4"})),
    ("not_reverse", "reverse_mortgage", frozenset({"2"})),
    ("closed_end", "open-end_line_of_credit", frozenset({"2"})),
    ("not_business", "business_or_commercial_purpose", frozenset({"2"})),
)
COHORT_REQUIRED_COLUMNS = {field for _, field, _ in COHORT_FILTERS} | {"census_tract"}


def check_columns(columns, required):
    """Reject missing or repeated headers before dictionaries hide a column."""
    columns = columns or []
    duplicates = [name for name, count in Counter(columns).items() if count > 1]
    if duplicates:
        raise ValueError(f"Duplicate CSV columns: {', '.join(sorted(duplicates))}")
    missing = set(required) - set(columns)
    if missing:
        raise ValueError(f"Missing required columns: {', '.join(sorted(missing))}")


def check_row(row, line_number):
    """DictReader uses None for extra fields or missing cells in short rows."""
    if None in row or any(value is None for value in row.values()):
        raise ValueError(f"Unexpected number of CSV fields near line {line_number}")
    if row["action_taken"] not in ACTION_LABELS:
        raise ValueError(f"Unknown action code near line {line_number}: {row['action_taken']!r}")


def is_cohort_member(row):
    """Require every cohort rule; exempt product flags do not mean 'no'."""
    return all(row[field] in allowed for _, field, allowed in COHORT_FILTERS)


def decision_summary(counts):
    """Return counts and a 0–1 rate; a zero denominator has no defined rate."""
    decisions = sum(counts[action] for action in DECISION_ACTIONS)
    denied = counts["3"]
    return {
        "n_originated": counts["1"],
        "n_approved_not_accepted": counts["2"],
        "n_denied": denied,
        "n_decisions": decisions,
        "denial_rate": denied / decisions if decisions else None,
    }


def has_usable_tract(geoid):
    """Check syntax and county only; this does not establish a boundary match."""
    return (
        len(geoid) == 11
        and geoid.isascii()
        and geoid.isdigit()
        and geoid.startswith(COUNTY)
    )


def file_sha256(path):
    """Record which exact source or generated file an audit describes."""
    with path.open("rb") as file:
        return hashlib.file_digest(file, "sha256").hexdigest()


def write_json(path, value):
    path.write_text(json.dumps(value, indent=2, sort_keys=True, allow_nan=False) + "\n", encoding="utf-8")


def check_output_paths(inputs, outputs):
    """Reject path collisions so an export cannot replace its own source."""
    input_paths = {path.resolve() for path in inputs}
    output_paths = [path.resolve() for path in outputs]
    if len(output_paths) != len(set(output_paths)) or input_paths.intersection(output_paths):
        raise ValueError("Input and output files must have distinct paths")
