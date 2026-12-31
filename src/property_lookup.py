"""Search local city property snapshots and build a sourced property facts report."""

import argparse
import csv
import html
import tempfile
from datetime import date, datetime, timezone
from decimal import Decimal, InvalidOperation
from pathlib import Path
from string import Template

from download_properties import DEFAULT_SNAPSHOTS, load_snapshot
from comparison_homes import build_comparisons, default_rules
from comparison_view import render_comparisons
from comparison_review import build_review
from review_view import render_review_overview
from hmda import PROJECT_ROOT, check_output_paths, file_sha256, write_json
from history_sources import DEFAULT_HISTORY
from neighborhood_history import build_history, render_cards
from property_finder import address_tokens, address_matches
from property_sources import SUPPORTED_SALES_YEARS, normalize_taxkey, site_address
from sales_periods import profile_sales, sales_definition, vacant_status


DEFAULT_REPORTS = PROJECT_ROOT / "reports"


def search_properties(csv_path, query, limit=20):
    """Return bounded address matches and the full match count; never choose a parcel silently."""
    if not isinstance(query,str): raise ValueError("Enter an address or ten-digit parcel ID")
    query = " ".join(query.upper().split())
    if sum(char.isalnum() for char in query) < 3 or len(query)>200 or type(limit) is not int or limit < 1:
        raise ValueError("Use at least three address characters and a positive result limit")
    tokens = address_tokens(query)
    try: exact_key = normalize_taxkey(query)
    except ValueError: exact_key = None
    matches, total = [], 0
    with csv_path.open(encoding="utf-8", newline="") as file:
        for row in csv.DictReader(file):
            address = site_address(row) or ""
            if (row["TAXKEY"]==exact_key if exact_key else query in address.upper() or address_matches(tokens,address)):
                total += 1
                if len(matches) < limit:
                    matches.append({"taxkey": row["TAXKEY"], "address": address,
                                    "assessment_year": row["YR_ASSMT"]})
    return matches, total


def find_property(csv_path, taxkey):
    """Require one exact parcel record, including when several parcels share an address."""
    taxkey = normalize_taxkey(taxkey)
    with csv_path.open(encoding="utf-8", newline="") as file:
        matches = [row for row in csv.DictReader(file) if row["TAXKEY"] == taxkey]
    if len(matches) != 1:
        raise ValueError(f"Expected one current city property record for {taxkey}; found {len(matches)}")
    return matches[0]


def recorded_sales(csv_path, taxkey, sales_year=2024, as_of=None):
    """Keep nonfuture selected-year parcel events, ordered by date and API row ID."""
    sales_definition(sales_year)
    as_of = as_of or datetime.now(timezone.utc).date()
    if type(as_of) is not date:
        raise ValueError("Sales cutoff must be a calendar date")
    taxkey = normalize_taxkey(taxkey)
    with csv_path.open(encoding="utf-8", newline="") as file:
        matches = [row for row in csv.DictReader(file) if row["taxkey"] == taxkey]
    def order(row):
        sold = datetime.strptime(row["Sale_date"], "%m/%d/%Y").date()
        if sold.year != sales_year:
            raise ValueError(f"A sale is outside the selected {sales_year} reporting year")
        return sold, int(row["_id"])
    ordered = sorted(matches, key=order, reverse=True)
    return [row for row in ordered if order(row)[0] <= as_of]


def number_label(value, suffix="", zero_missing=False, money=False):
    """Format finite nonnegative source numbers; expose missing/invalid values explicitly."""
    raw = str(value or "").strip()
    if not raw:
        return "Not recorded"
    try:
        number = Decimal(raw)
    except InvalidOperation:
        return f"Not established (source: {raw})"
    if not number.is_finite() or number < 0 or (zero_missing and number == 0):
        return f"Not established (source: {raw})"
    formatted = f"{number:,.0f}" if number == number.to_integral_value() else f"{number:,.2f}"
    return ("$" if money else "") + formatted + suffix


def build_report(taxkey, snapshot_dir=DEFAULT_SNAPSHOTS, output_dir=DEFAULT_REPORTS, history_dir=DEFAULT_HISTORY,
                 comparison_rules_path=None, sales_year=2024):
    """Render recorded facts, scoped history, and transparent historical comparison candidates."""
    sales_definition(sales_year)
    comparison_rules_path = comparison_rules_path or default_rules(sales_year)
    taxkey = normalize_taxkey(taxkey)
    property_csv, property_meta = load_snapshot("mprop", snapshot_dir)
    sales_csv, sales_meta = load_snapshot(f"sales_{sales_year}", snapshot_dir)
    property_row = find_property(property_csv, taxkey)
    as_of = date.fromisoformat(sales_meta["retrieved_at_utc"][:10])
    period = profile_sales(sales_csv, sales_year, as_of)
    sales = recorded_sales(sales_csv, taxkey, sales_year, as_of)
    comparisons = build_comparisons(property_csv, sales_csv, taxkey, comparison_rules_path, sales_year, as_of)
    if (comparisons["inputs"]["mprop_csv_sha256"] != property_meta["csv_sha256"]
            or comparisons["inputs"]["sales_csv_sha256"] != sales_meta["csv_sha256"]):
        raise ValueError("Comparison inputs do not match the verified property/sales snapshots")
    review = build_review(comparisons, property_meta, sales_meta, history_dir)
    history = build_history(taxkey, history_dir)
    address = site_address(property_row) or "Site address not recorded"
    name = f"property_{taxkey}" + (f"_sales_{sales_year}" if sales_year != 2024 else "")
    report_path, metadata_path = output_dir / f"{name}.html", output_dir / f"{name}.json"
    template_path = PROJECT_ROOT / "templates/property_report.html"
    check_output_paths([property_csv, sales_csv, template_path, comparison_rules_path], [report_path, metadata_path])
    facts = [
        ("Parcel taxkey", taxkey), ("Assessment year", property_row["YR_ASSMT"] or "Not recorded"),
        ("Assessment class (source code)", property_row["C_A_CLASS"] or "Not recorded"),
        ("Land assessment", number_label(property_row["C_A_LAND"], money=True)),
        ("Improvements assessment", number_label(property_row["C_A_IMPRV"], money=True)),
        ("Lot area", number_label(property_row["LOT_AREA"], " sq ft", zero_missing=True)),
        ("Recorded units", number_label(property_row["NR_UNITS"])),
        ("Recorded bedrooms", number_label(property_row["BEDROOMS"])),
        ("Recorded full baths", number_label(property_row["BATHS"])),
        ("Recorded half baths", number_label(property_row["POWDER_ROOMS"])),
    ]
    facts_html = "".join(f"<div><dt>{html.escape(label)}</dt><dd>{html.escape(value)}</dd></div>" for label, value in facts)
    sales_html = []
    for row in sales:
        sold = datetime.strptime(row["Sale_date"], "%m/%d/%Y").date()
        cells = [sold.isoformat(), number_label(row["Sale_price"], money=True), row["PropType"],
                 row["Address"], "Yes" if vacant_status(row, sales_year) == "Y" else
                 "No" if vacant_status(row, sales_year) == "N" else "Not established"]
        sales_html.append("<tr>" + "".join(f"<td>{html.escape(cell)}</td>" for cell in cells) + "</tr>")
    if not sales:
        sales_html.append(f'<tr><td colspan="5">No nonfuture matching rows in the selected {sales_year} valid-sales file. '
                          'This does not establish that the property has never sold.</td></tr>')
    generated = datetime.now(timezone.utc).isoformat()
    values = {
        "address": address, "taxkey": taxkey, "assessment_year": property_row["YR_ASSMT"] or "not recorded",
        "assessment_total": number_label(property_row["C_A_TOTAL"], money=True),
        "building_area": number_label(property_row["BLDG_AREA"], " sq ft", zero_missing=True),
        "year_built": number_label(property_row["YR_BUILT"], zero_missing=True).replace(",", ""),
        "sales_year": str(sales_year),
        "coverage_kind": "Current-year published file; coverage may be partial." if period["calendar_status"] == "current_year_published_file" else "Past reporting year; coverage can still be incomplete or revised.",
        "observed_start": period["earliest_sale_date"] or "None recorded",
        "observed_end": period["latest_sale_date"] or "None recorded",
        "usable_end": period["latest_nonfuture_sale_date"] or "None recorded",
        "source_rows": f'{period["observed_sale_rows"]:,}',
        "future_count": str(len(period["future_dated_rows"])), "sales_cutoff": as_of.isoformat(),
        "sale_count": str(len(sales)), "property_modified": property_meta["resource_last_modified"],
        "property_retrieved": property_meta["retrieved_at_utc"], "sales_modified": sales_meta["resource_last_modified"],
        "sales_retrieved": sales_meta["retrieved_at_utc"], "property_snapshot": property_meta["snapshot_id"],
        "sales_snapshot": sales_meta["snapshot_id"], "generated": generated, "json_filename": metadata_path.name,
    }
    markup = Template(template_path.read_text(encoding="utf-8")).substitute(
        **{key: html.escape(value, quote=True) for key, value in values.items()},
        facts=facts_html, sales_rows="".join(sales_html), history_cards=render_cards(history),
        comparison_section=render_comparisons(comparisons, number_label, review),
        review_section=render_review_overview(review),
    )
    output_dir.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".property-report-", dir=output_dir) as directory:
        temporary = Path(directory)
        (temporary / "report.html").write_text(markup, encoding="utf-8")
        write_json(temporary / "report.json", {
            "format_version": 2, "taxkey": taxkey, "generated_at_utc": generated,
            "report_sha256": file_sha256(temporary / "report.html"), "published": False,
            "property": property_row, "sales": sales, "sales_period": period,
            "neighborhood_history": history,
            "comparison_homes": comparisons, "comparison_review": review,
            "sources": {"mprop": property_meta, f"sales_{sales_year}": sales_meta},
            "interpretation": "Recorded city property facts and selected historical sales; no estimated fair value or causal finding.",
        })
        (temporary / "report.html").replace(report_path)
        (temporary / "report.json").replace(metadata_path)
    return report_path, metadata_path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    selection = parser.add_mutually_exclusive_group(required=True)
    selection.add_argument("--address", help="Search part of a site address; use source abbreviations such as AV or ST")
    selection.add_argument("--taxkey", help="Build a report for one ten-digit parcel ID")
    parser.add_argument("--snapshot-dir", type=Path, default=DEFAULT_SNAPSHOTS)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_REPORTS)
    parser.add_argument("--history-dir", type=Path, default=DEFAULT_HISTORY, help="Prepared local historical geography")
    parser.add_argument("--sales-year", type=int, choices=SUPPORTED_SALES_YEARS, default=2024, help="One explicit annual sales resource; default preserves the 2024 baseline")
    parser.add_argument("--comparison-rules", type=Path, default=None, help="Recorded comparison settings JSON")
    args = parser.parse_args()
    try:
        if args.address is not None:
            csv_path, _ = load_snapshot("mprop", args.snapshot_dir)
            matches, total = search_properties(csv_path, args.address)
            print(f"{total:,} matching parcels; showing {len(matches)}. Select a taxkey to build its report.")
            for match in matches:
                print(f"{match['taxkey']} | {match['address']} | assessment year {match['assessment_year']}")
        else:
            report, data = build_report(args.taxkey, args.snapshot_dir, args.output_dir, args.history_dir, args.comparison_rules, args.sales_year)
            print(f"Property report: {report}\nSource facts and audit: {data}")
    except (OSError, ValueError) as error:
        parser.exit(1, f"Could not look up property: {error}\nRun download_properties.py for mprop and sales_{args.sales_year} if snapshots are missing.\n")


if __name__ == "__main__":
    main()
