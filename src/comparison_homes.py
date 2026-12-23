"""Select auditable city-wide physical matches from the selected annual recorded sales cohort."""

import csv
import json
import math
from collections import Counter, defaultdict
from datetime import date, datetime, timezone
from decimal import Decimal, InvalidOperation

from hmda import PROJECT_ROOT, check_columns, file_sha256
from property_sources import PROPERTY_FIELDS, normalize_taxkey
from sales_periods import sales_definition, vacant_status


DEFAULT_RULES = PROJECT_ROOT / "content/comparison_rules.json"
RANKING = ["building_area_relative_difference", "year_built_absolute_difference", "bedroom_absolute_difference",
           "full_bath_absolute_difference", "half_bath_absolute_difference", "lot_area_relative_difference", "taxkey"]
OUTCOMES = (
    "subject_parcel", "sale_property_type", "vacant_or_unknown", "sale_unit_count", "sale_date_or_year",
    "future_sale_date", "sale_price", "unmatched_parcel", "ambiguous_parcel", "current_property_type", "current_unit_count",
    "incomplete_physical_fields", "assessment_year_mismatch", "construction_after_sale",
    "building_area_window", "year_built_window", "bedroom_window", "full_bath_window", "half_bath_window",
    "lot_area_window", "eligible", "not_evaluated",
)


def numeric_value(raw, minimum=0, maximum=None, whole=False):
    """Parse a finite recorded number without turning unknown text into zero."""
    if not isinstance(raw, str) or not raw.strip():
        return None
    try:
        value = Decimal(raw.strip())
    except InvalidOperation:
        return None
    if (not value.is_finite() or value < minimum or (maximum is not None and value > maximum)
            or (whole and value != value.to_integral_value())):
        return None
    return int(value) if whole else value


def default_rules(year=2024):
    """Select the pinned settings for an explicitly supported annual sales resource."""
    sales_definition(year)
    return DEFAULT_RULES if year == 2024 else PROJECT_ROOT / f"content/comparison_rules_{year}.json"


def load_rules(path=DEFAULT_RULES):
    """Validate supported scope and editable windows; ranking is a fixed declared method."""
    rules = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(rules, dict):
        raise ValueError("Comparison rules must be a JSON object")
    sales_definition(rules.get("sales_year"))
    if (
        rules.get("format_version"), rules.get("sales_year"), rules.get("assessment_class"),
        rules.get("units"), rules.get("sale_property_type"), rules.get("sale_vacant_flag"), rules.get("ranking")
    ) != (1, rules["sales_year"], "1", 1, "Residential", "N", RANKING):
        raise ValueError("Unsupported comparison scope or ranking; review the method before changing it")
    if not isinstance(rules.get("rule_id"), str) or not rules["rule_id"].strip():
        raise ValueError("Comparison rules require a method version")
    for field, upper in (("building_area_tolerance", 1), ("lot_area_tolerance", 1)):
        if type(rules.get(field)) not in {int, float} or numeric_value(str(rules[field]), 0, upper) is None:
            raise ValueError(f"Comparison {field} must be a proportion between zero and one")
    for field, lower, upper in (("year_built_tolerance", 0, 100), ("bedroom_tolerance", 0, 3),
                                ("full_bath_tolerance", 0, 3), ("half_bath_tolerance", 0, 3), ("display_limit", 1, 12)):
        if type(rules.get(field)) is not int or not lower <= rules[field] <= upper:
            raise ValueError(f"Comparison {field} is outside the supported range")
    if rules.get("sale_per_parcel") != f"Latest eligible {rules['sales_year']} sale; same-date ties use the highest API row ID":
        raise ValueError("Unsupported repeated-sale selection rule")
    if rules.get("scope") != "City-wide physical matches; no distance or neighborhood restriction":
        raise ValueError("The comparison scope label does not describe this method")
    return rules


def csv_rows(path, required):
    """Stream checked rows from verified exports without changing their source bytes."""
    with path.open(encoding="utf-8", newline="") as file:
        reader = csv.DictReader(file)
        check_columns(reader.fieldnames, required)
        for line, row in enumerate(reader, 2):
            if None in row or any(value is None for value in row.values()):
                raise ValueError(f"Malformed comparison-source CSV near line {line}")
            yield row


def physical_features(row):
    """Use MPROP measurements consistently for subject and candidate; return unresolved fields."""
    year = numeric_value(row["YR_ASSMT"], 1900, 2100, whole=True)
    values = {
        "assessment_year": year, "units": numeric_value(row["NR_UNITS"], 1, whole=True),
        "building_area_sqft": numeric_value(row["BLDG_AREA"], Decimal("0.00001")),
        "lot_area_sqft": numeric_value(row["LOT_AREA"], Decimal("0.00001")),
        "year_built": numeric_value(row["YR_BUILT"], 1700, year or 2100, whole=True),
        "bedrooms": numeric_value(row["BEDROOMS"], 1, whole=True),
        "full_baths": numeric_value(row["BATHS"], 1, whole=True),
        "half_baths": numeric_value(row["POWDER_ROOMS"], 0, whole=True),
    }
    return values, [field for field, value in values.items() if value is None]


def json_numbers(values):
    converted = {key: float(value) if isinstance(value, Decimal) else value for key, value in values.items()}
    if any(isinstance(value, float) and not math.isfinite(value) for value in converted.values()):
        raise ValueError("A comparison measurement is outside the supported numeric range")
    return converted


def physical_differences(subject, candidate):
    """Signed differences are candidate minus subject; relative areas use the subject denominator."""
    return {
        "building_area_sqft": candidate["building_area_sqft"] - subject["building_area_sqft"],
        "building_area_relative": candidate["building_area_sqft"] / subject["building_area_sqft"] - 1,
        "year_built": candidate["year_built"] - subject["year_built"],
        "bedrooms": candidate["bedrooms"] - subject["bedrooms"],
        "full_baths": candidate["full_baths"] - subject["full_baths"],
        "half_baths": candidate["half_baths"] - subject["half_baths"],
        "lot_area_sqft": candidate["lot_area_sqft"] - subject["lot_area_sqft"],
        "lot_area_relative": candidate["lot_area_sqft"] / subject["lot_area_sqft"] - 1,
    }


def evaluate_sale(row, subject_key, subject, properties, rules, as_of=None):
    """Attribute each source row to its first failed eligibility rule or to the matching pool."""
    key = row["taxkey"]
    if key == subject_key:
        return "subject_parcel", None
    if row["PropType"] != rules["sale_property_type"]:
        return "sale_property_type", None
    if vacant_status(row, rules["sales_year"]) != rules["sale_vacant_flag"]:
        return "vacant_or_unknown", None
    if numeric_value(row["Units"], 1, whole=True) != rules["units"]:
        return "sale_unit_count", None
    try:
        date = datetime.strptime(row["Sale_date"], "%m/%d/%Y").date()
    except ValueError:
        return "sale_date_or_year", None
    if date.year != rules["sales_year"]:
        return "sale_date_or_year", None
    if date > (as_of or datetime.now(timezone.utc).date()):
        return "future_sale_date", None
    price = numeric_value(row["Sale_price"])
    if price is None or price <= 0:
        return "sale_price", None
    matches = properties.get(key, [])
    if not matches:
        return "unmatched_parcel", None
    if len(matches) != 1:
        return "ambiguous_parcel", None
    property_row = matches[0]
    if property_row["C_A_CLASS"] != rules["assessment_class"]:
        return "current_property_type", None
    units = numeric_value(property_row["NR_UNITS"], 1, whole=True)
    if units is not None and units != rules["units"]:
        return "current_unit_count", None
    features, missing = physical_features(property_row)
    if missing:
        return "incomplete_physical_fields", None
    if features["assessment_year"] != subject["assessment_year"]:
        return "assessment_year_mismatch", None
    if features["year_built"] > date.year:
        return "construction_after_sale", None
    differences = physical_differences(subject, features)
    windows = (
        ("building_area_window", abs(differences["building_area_relative"]) <= Decimal(str(rules["building_area_tolerance"]))),
        ("year_built_window", abs(differences["year_built"]) <= rules["year_built_tolerance"]),
        ("bedroom_window", abs(differences["bedrooms"]) <= rules["bedroom_tolerance"]),
        ("full_bath_window", abs(differences["full_baths"]) <= rules["full_bath_tolerance"]),
        ("half_bath_window", abs(differences["half_baths"]) <= rules["half_bath_tolerance"]),
        ("lot_area_window", abs(differences["lot_area_relative"]) <= Decimal(str(rules["lot_area_tolerance"]))),
    )
    for reason, passes in windows:
        if not passes:
            return reason, None
    order = tuple(abs(differences[field]) for field in (
        "building_area_relative", "year_built", "bedrooms", "full_baths", "half_baths", "lot_area_relative")) + (key,)
    return "eligible", {"taxkey": key, "property": property_row, "features": json_numbers(features),
                        "differences": json_numbers(differences), "sale": row, "sale_date": date.isoformat(), "order": order}


def build_comparisons(property_csv, sales_csv, taxkey, rules_path=None, sales_year=2024, as_of=None):
    """Keep the full ranked pool and row accounting; a short displayed list never hides its selection."""
    definition = sales_definition(sales_year)
    rules_path = rules_path or default_rules(sales_year)
    as_of = as_of or datetime.now(timezone.utc).date()
    if type(as_of) is not date:
        raise ValueError("Comparison cutoff must be a calendar date")
    taxkey = normalize_taxkey(taxkey)
    hashes = {"mprop_csv_sha256": file_sha256(property_csv), "sales_csv_sha256": file_sha256(sales_csv),
              "rules_sha256": file_sha256(rules_path)}
    rules = load_rules(rules_path)
    if rules["sales_year"] != sales_year:
        raise ValueError("Comparison rules do not match the selected sales year")
    sales = list(csv_rows(sales_csv, definition["fields"]))
    seen = set()
    for row in sales:
        normalize_taxkey(row["taxkey"])
        row_id = numeric_value(row["_id"], 1, whole=True)
        if row_id is None or row_id in seen:
            raise ValueError("Comparison sales need unique positive API row IDs")
        seen.add(row_id)
    keys = {row["taxkey"] for row in sales} | {taxkey}
    properties = defaultdict(list)
    for row in csv_rows(property_csv, PROPERTY_FIELDS):
        if row["TAXKEY"] in keys:
            properties[row["TAXKEY"]].append(row)
    if len(properties[taxkey]) != 1:
        raise ValueError("Comparison subject requires exactly one current property record")
    subject_row = properties[taxkey][0]
    subject, missing = physical_features(subject_row)
    unsupported = (subject_row["C_A_CLASS"] != rules["assessment_class"]
                   or (subject["units"] is not None and subject["units"] != rules["units"]))
    status = "subject_unsupported" if unsupported else "subject_incomplete" if missing else "no_matches"
    groups, counts, audit = defaultdict(list), Counter(), []
    for row in sorted(sales, key=lambda row: int(row["_id"])):
        outcome, candidate = ("not_evaluated", None) if unsupported or missing else evaluate_sale(row, taxkey, subject, properties, rules, as_of)
        counts[outcome] += 1
        audit.append({"api_row_id": row["_id"], "taxkey": row["taxkey"], "outcome": outcome})
        if candidate:
            groups[row["taxkey"]].append(candidate)
    pool = []
    for candidates in groups.values():
        ordered = sorted(candidates, key=lambda candidate: (candidate["sale_date"], int(candidate["sale"]["_id"])), reverse=True)
        chosen = ordered[0]
        pool.append({**chosen, "eligible_sales": [candidate["sale"] for candidate in ordered]})
    pool.sort(key=lambda candidate: candidate["order"])
    for rank, candidate in enumerate(pool, 1):
        candidate.pop("order")
        candidate["rank"] = rank
        candidate["displayed"] = rank <= rules["display_limit"]
    if pool:
        status = "matches"
    if sum(counts.values()) != len(sales) or sum(len(candidate["eligible_sales"]) for candidate in pool) != counts["eligible"]:
        raise ValueError("Comparison row accounting did not reconcile")
    final_hashes = {"mprop_csv_sha256": file_sha256(property_csv), "sales_csv_sha256": file_sha256(sales_csv),
                    "rules_sha256": file_sha256(rules_path)}
    if hashes != final_hashes:
        raise ValueError("Comparison source or rule file changed during processing")
    return {
        "format_version": 1, "sales_year": sales_year, "as_of_date": as_of.isoformat(), "status": status, "subject_taxkey": taxkey, "subject_features": json_numbers(subject),
        "subject_missing_fields": missing, "rules": rules, "inputs": hashes,
        "source_sale_rows": len(sales), "row_outcomes": {reason: counts[reason] for reason in OUTCOMES},
        "eligible_sale_rows": counts["eligible"], "eligible_parcels": len(pool),
        "displayed_count": min(len(pool), rules["display_limit"]), "candidate_pool": pool, "sale_audit": audit,
        "timing_note": f"{sales_year} sale prices; matching uses the recorded MPROP snapshot characteristics, not verified sale-date condition.",
        "interpretation": "City-wide physical research matches; no inferred fair value, price adjustment, or finding of discrimination.",
    }
