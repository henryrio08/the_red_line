"""Render physical comparison examples, their differences, and the selection audit."""

import html

from property_sources import site_address
from report_sections import render_disclosure
from review_view import render_candidate_review


OUTCOME_LABELS = {
    "subject_parcel": "Subject property's own sales", "sale_property_type": "Other sale property type",
    "vacant_or_unknown": "Sold as vacant land or flag unresolved", "sale_unit_count": "Not one recorded unit at sale",
    "sale_date_or_year": "Invalid date or outside selected year", "future_sale_date": "Sale date after snapshot retrieval", "sale_price": "Missing, nonfinite, or nonpositive price",
    "unmatched_parcel": "No current parcel match", "ambiguous_parcel": "Multiple current parcel matches",
    "current_property_type": "Other current assessment class", "current_unit_count": "Other current unit count",
    "incomplete_physical_fields": "Incomplete physical matching inputs", "assessment_year_mismatch": "Different assessment year",
    "construction_after_sale": "Recorded construction after sale", "building_area_window": "Outside building-area window",
    "year_built_window": "Outside construction-year window", "bedroom_window": "Outside bedroom window",
    "full_bath_window": "Outside full-bath window", "half_bath_window": "Outside half-bath window",
    "lot_area_window": "Outside lot-area window", "eligible": "Eligible sale rows before grouping by parcel",
    "not_evaluated": "Not evaluated because the subject is unsupported or incomplete",
}
FEATURE_LABELS = {
    "assessment_year": "Assessment year", "units": "Recorded units", "building_area_sqft": "Building area",
    "lot_area_sqft": "Lot area", "year_built": "Year built", "bedrooms": "Bedrooms",
    "full_baths": "Full baths", "half_baths": "Half baths",
}


def difference_label(value, suffix=""):
    """Show direction explicitly; a zero difference is a match, not a missing input."""
    if value == 0:
        return "same"
    amount = f"{value:+,.0f}" if value == int(value) else f"{value:+,.1f}"
    return amount + suffix


def render_candidate(candidate, number_label, review_item=None, subject_location=None):
    """Format one selected home's source facts; never calculate a price adjustment."""
    features, differences, sale = candidate["features"], candidate["differences"], candidate["sale"]
    address = site_address(candidate["property"]) or "Site address not recorded"
    area_change = (difference_label(differences["building_area_sqft"], " sq ft")
                   + (f' ({differences["building_area_relative"]:+.1%})' if differences["building_area_relative"] else ""))
    lot_change = (difference_label(differences["lot_area_sqft"], " sq ft")
                  + (f' ({differences["lot_area_relative"]:+.1%})' if differences["lot_area_relative"] else ""))
    rows = [
        ("Building area", number_label(str(features["building_area_sqft"]), " sq ft"), area_change),
        ("Year built", str(features["year_built"]), difference_label(differences["year_built"], " years")),
        ("Bedrooms", str(features["bedrooms"]), difference_label(differences["bedrooms"])),
        ("Full baths", str(features["full_baths"]), difference_label(differences["full_baths"])),
        ("Half baths", str(features["half_baths"]), difference_label(differences["half_baths"])),
        ("Lot area", number_label(str(features["lot_area_sqft"]), " sq ft"), lot_change),
    ]
    table_rows = "".join(f'<tr><th scope="row">{html.escape(label)}</th><td>{html.escape(value)}</td>'
                         f'<td>{html.escape(delta)}</td></tr>' for label, value, delta in rows)
    sale_rows = "".join(f'<li>{html.escape(row["Sale_date"])} · {html.escape(number_label(row["Sale_price"], money=True))}'
                         f' · source row {html.escape(row["_id"])}</li>' for row in candidate["eligible_sales"])
    review_markup = render_candidate_review(review_item, subject_location) if review_item is not None else ""
    title_id = f'comparison-home-{candidate["rank"]}'
    sale_details = (
        f'<p>Sale-file address: {html.escape(sale["Address"])}</p>'
        f'<p>Sale-file finished area: {html.escape(number_label(sale["FinishedSqft"], " sq ft", zero_missing=True))}.'
        ' This is a separate recorded measure from the MPROP building area used above.</p>'
        f'<p>Sale-file year built: {html.escape(sale["Year_Built"] or "Not recorded")}. '
        'Physical characteristics may have changed between the sale and the property snapshot.</p>'
        f'<p>{len(candidate["eligible_sales"])} eligible sale row(s) for this parcel; the latest eligible date is displayed. '
        'Same-date ties use the highest source row ID.</p>'
        f'<ul>{sale_rows}</ul>'
    )
    return (
        f'<article class="comparison-card" aria-labelledby="{title_id}">'
        f'<p class="eyebrow">Physical rank {candidate["rank"]} · one-unit residential</p>'
        f'<h3 id="{title_id}">{html.escape(address)}</h3>'
        f'<p class="comparison-price">{html.escape(number_label(sale["Sale_price"], money=True))}'
        f'<span>Recorded sale · {html.escape(candidate["sale_date"])}</span></p>'
        f'<p class="note">Parcel {html.escape(candidate["taxkey"])} · MPROP assessment year {features["assessment_year"]}</p>'
        f'<div class="table-scroll" role="region" aria-label="Physical differences for comparison {candidate["rank"]}" tabindex="0"><table><caption>Recorded facts and differences from the subject</caption>'
        '<thead><tr><th scope="col">Feature</th><th scope="col">This home</th><th scope="col">Difference</th></tr></thead>'
        f'<tbody>{table_rows}</tbody></table></div>'
        f'{review_markup}'
        + render_disclosure('Sale record and repeat sales', sale_details, 'comparison-sale-details') + '</article>'
    )


def render_comparisons(result, number_label, review=None):
    """Render explicit scope and state, a bounded list, and auditable selection rules."""
    rules, features, status = result["rules"], result["subject_features"], result["status"]
    messages = {
        "subject_unsupported": ("This property needs a different comparison definition",
                                "The first cohort covers residential assessment class 1 with one recorded unit. No comparison homes were selected for this property type."),
        "subject_incomplete": ("The subject's matching inputs need review",
                               "Required physical fields are missing or unresolved. The search has not substituted zeroes or widened its rules."),
        "no_matches": ("No homes meet these physical windows",
                       "The declared search returned no eligible other parcels. The rules were not widened automatically."),
        "matches": (f'{result["displayed_count"]} homes from {result["eligible_parcels"]:,} eligible parcels',
                    f"These city-wide candidates are ordered by recorded physical differences. Their {rules['sales_year']} sale prices are shown as recorded examples."),
    }
    title, body = messages[status]
    state = f'<div class="comparison-state"><h3>{html.escape(title)}</h3><p>{html.escape(body)}</p></div>'
    if status == "subject_incomplete":
        missing = ", ".join(FEATURE_LABELS[field] for field in result["subject_missing_fields"])
        state += f'<p class="note">Inputs to review: {html.escape(missing)}.</p>'
    subject_rows = []
    for field in ("building_area_sqft", "year_built", "bedrooms", "full_baths", "half_baths", "lot_area_sqft"):
        value = features.get(field)
        formatted = ("Not established" if value is None else str(value) if field == "year_built"
                     else number_label(str(value), " sq ft" if field.endswith("sqft") else ""))
        subject_rows.append(f'<div><dt>{FEATURE_LABELS[field]}</dt><dd>{html.escape(formatted)}</dd></div>')
    subject_markup = '<div class="comparison-subject"><h3>Subject matching inputs</h3><dl>' + "".join(subject_rows) + '</dl></div>'
    review_items = {item["taxkey"]: item for item in review["candidates"]} if review is not None else {}
    cards = "".join(render_candidate(candidate, number_label, review_items.get(candidate["taxkey"]),
                                    review["subject_location"] if review is not None else None)
                    for candidate in result["candidate_pool"] if candidate["displayed"])
    windows = (f'Building area ±{rules["building_area_tolerance"] * 100:g}%; construction year ±{rules["year_built_tolerance"]} years; '
               f'bedrooms ±{rules["bedroom_tolerance"]}; full baths ±{rules["full_bath_tolerance"]}; '
               f'half baths ±{rules["half_bath_tolerance"]}; lot area ±{rules["lot_area_tolerance"] * 100:g}%. Bounds are inclusive.')
    accounting = "".join(f'<tr><th scope="row">{html.escape(OUTCOME_LABELS[reason])}</th><td>{count:,}</td></tr>'
                         for reason, count in result["row_outcomes"].items() if count)
    rules_body = (
        f'<p><strong>{html.escape(rules["scope"])}</strong>. Distance and neighborhood are not used in this ranking.</p>'
        '<p>Subject and candidates must have one recorded unit, residential assessment class 1, matching assessment years, '
        f'and usable physical fields. Selected sale rows must record a one-unit residential sale in {rules["sales_year"]}, a positive price, '
        'and no vacant-land flag. Future dates and known construction after the sale are excluded.</p>'
        f'<p>{html.escape(windows)}</p>'
        '<p>Smaller building-area differences rank first, then construction year, bedrooms, full baths, half baths, '
        'and lot area. Parcel IDs break exact ties. Sale-price magnitude and assessment amounts do not determine this order.</p>'
        f'<p>One parcel appears once, using its latest eligible {rules["sales_year"]} sale. Up to {rules["display_limit"]} parcels are displayed. '
        'All ranked candidates and eligible alternative sale rows remain in the JSON export.</p>'
        f'<p>Source rows: {result["source_sale_rows"]:,}; eligible sale rows: {result["eligible_sale_rows"]:,}; '
        f'eligible parcels: {result["eligible_parcels"]:,}. Each row receives its first exclusion reason or an eligible outcome.</p>'
        '<div class="table-scroll" role="region" aria-label="Source-row outcomes" tabindex="0"><table><caption>Source-row outcomes</caption>'
        f'<thead><tr><th scope="col">Outcome</th><th scope="col">Rows</th></tr></thead><tbody>{accounting}</tbody></table></div>'
        f'<p class="note">Method: {html.escape(rules["rule_id"])}. Exact resolved settings and input identities accompany the report.</p>'
    )
    rules_markup = '<div class="comparison-rules">' + render_disclosure('Selection rules and source-row accounting', rules_body, 'rules-details') + '</div>'
    return state + subject_markup + ('<div class="comparison-grid">' + cards + '</div>' if cards else "") + rules_markup
