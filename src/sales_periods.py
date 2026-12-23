"""Explicit annual sales contracts, source-code adapters, and observed-date coverage."""

import csv
from collections import Counter
from datetime import date, datetime, timezone

from hmda import check_columns
from property_sources import SOURCES, SUPPORTED_SALES_YEARS, normalize_taxkey


def sales_definition(year):
    if type(year) is not int or year not in SUPPORTED_SALES_YEARS:
        raise ValueError("Select a verified sales year: 2024, 2025, or 2026")
    return SOURCES[f"sales_{year}"]


def vacant_status(row, year):
    """Interpret only the declared raw codes; unknown never means 'not vacant'."""
    definition = sales_definition(year)
    raw = row.get(definition["vacant_field"])
    return definition["vacant_codes"].get(raw.strip()) if isinstance(raw, str) else None


def profile_sales(path, year, as_of=None):
    """Validate every sale date and describe observed coverage without claiming completeness."""
    definition = sales_definition(year)
    as_of = as_of or datetime.now(timezone.utc).date()
    if type(as_of) is not date:
        raise ValueError("Sales coverage requires an explicit calendar date")
    months, keys, flags, statuses, nulls = Counter(), Counter(), Counter(), Counter(), Counter()
    earliest = latest = latest_usable = None
    future_rows = []
    count = 0
    with path.open(encoding="utf-8", newline="") as file:
        reader = csv.DictReader(file)
        check_columns(reader.fieldnames, definition["fields"])
        for line, row in enumerate(reader, 2):
            if None in row or any(value is None for value in row.values()):
                raise ValueError(f"Malformed sales row near line {line}")
            try:
                sold = datetime.strptime(row["Sale_date"], "%m/%d/%Y").date()
            except ValueError as error:
                raise ValueError(f"Invalid sale date near line {line}") from error
            if sold.year != year:
                raise ValueError(f"Sale date outside the selected {year} resource near line {line}")
            if sold > as_of:
                future_rows.append({"api_row_id": row["_id"], "taxkey": row["taxkey"], "sale_date": sold.isoformat()})
            else:
                latest_usable = max(latest_usable, sold) if latest_usable else sold
            key = normalize_taxkey(row["taxkey"])
            if key != row["taxkey"]:
                raise ValueError("Source sales taxkeys changed format")
            earliest = min(earliest, sold) if earliest else sold
            latest = max(latest, sold) if latest else sold
            months[sold.month] += 1
            keys[key] += 1
            raw = row[definition["vacant_field"]]
            flags[raw if raw.strip() else "(empty)"] += 1
            statuses[vacant_status(row, year) or "unknown"] += 1
            nulls.update(field for field in definition["fields"] if row[field].strip().upper() in {"NULL", "NA", "N/A"})
            count += 1
    return {
        "reporting_year": year, "as_of_date": as_of.isoformat(), "observed_sale_rows": count,
        "earliest_sale_date": earliest.isoformat() if earliest else None,
        "latest_sale_date": latest.isoformat() if latest else None,
        "latest_nonfuture_sale_date": latest_usable.isoformat() if latest_usable else None,
        "future_dated_rows": future_rows,
        "future_date_policy": "Retain raw source rows; exclude dates after snapshot retrieval from recorded events and comparison eligibility.",
        "monthly_counts": {f"{year}-{month:02d}": months[month] for month in range(1, 13)},
        "distinct_taxkeys": len(keys), "parcels_with_multiple_rows": sum(value > 1 for value in keys.values()),
        "vacant_source_field": definition["vacant_field"], "raw_vacant_flag_counts": dict(sorted(flags.items())),
        "interpreted_vacant_counts": {key: statuses[key] for key in ("N", "Y", "unknown")},
        "literal_missing_counts": {field: nulls[field] for field in definition["fields"]},
        "calendar_status": "current_year_published_file" if year == as_of.year else "past_reporting_year",
        "coverage_note": "Observed dates describe this published file, not all real-world transfers. Coverage can be partial or revised.",
    }
