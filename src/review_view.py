"""Render descriptive location facts and unfinished condition review without scoring homes."""

import html
from datetime import datetime, timezone

from report_sections import render_disclosure


LOCATION_LABELS = {
    "available": "Prepared parcel geometry", "not_prepared": "Parcel geometry not prepared",
    "parcel_not_found": "No parcel feature returned by the source", "ambiguous_parcel": "Multiple parcel features require review",
}
CHECK_LABELS = {
    "same_recorded_value": "Recorded values agree", "different_recorded_values": "Recorded values differ",
    "not_comparable": "Unresolved input",
}


def geometry_dates(source):
    """Format source Unix-millisecond dates independently of our retrieval date."""
    dates = []
    for value in source.get("source_geometry_timestamps", []):
        if type(value) in {int, float} and value > 0:
            try:
                dates.append(datetime.fromtimestamp(value / 1000, timezone.utc).isoformat())
                continue
            except (ValueError, OverflowError, OSError):
                pass
        dates.append("Not established")
    return ", ".join(dates) or "Not established"


def render_location_source(location, label):
    """Expose unavailable states and the source/version behind each available point."""
    source = location["source"]
    markup = f'<p><strong>{html.escape(label)}:</strong> {LOCATION_LABELS[location["status"]]}.</p>'
    if source:
        markup += (f'<p class="note">Source geometry date (UTC): {html.escape(geometry_dates(source))}<br>'
                   f'Retrieved (UTC): {html.escape(source["retrieved_at_utc"])}<br>'
                   f'Geometry snapshot: {html.escape(source["snapshot_id"])}</p>')
    return markup


def render_candidate_review(item, subject_location):
    """Attach distance and source disagreements to a candidate without changing its rank."""
    distance = item["distance_miles"]
    if distance is not None:
        label = "less than 0.01 mi" if 0 < distance < .01 else f"{distance:.2f} mi"
        location = f'{label} from the subject (straight line between parcel centers).'
    else:
        label = LOCATION_LABELS[subject_location["status"]] if subject_location["status"] != "available" else LOCATION_LABELS[item["location"]["status"]]
        location = f'Unavailable: {label.lower()}.'
    rows = "".join(
        '<tr>' + ''.join(f'<td>{html.escape(value)}</td>' for value in (
            check["label"], check["sale_raw"] or "Not recorded", check["current_raw"] or "Not recorded", CHECK_LABELS[check["status"]])) + '</tr>'
        for check in item["record_checks"])
    details = (
        '<p>Distances describe approximate parcel centers. They do not establish route length, location suitability, or neighborhood quality.</p>'
        + render_location_source(subject_location, "Subject geometry")
        + render_location_source(item["location"], "This home's geometry")
        + f'<p>Selected sale: {html.escape(item["sale_date"])}. Sale-file style (raw): {html.escape(item["sale_style_raw"] or "Not recorded")}.</p>'
        f'<div class="table-scroll" role="region" aria-label="Sale and property record checks for parcel {html.escape(item["taxkey"], quote=True)}" tabindex="0"><table><caption>Selected sale file versus MPROP snapshot</caption>'
        '<thead><tr><th scope="col">Field</th><th scope="col">Sale file</th><th scope="col">MPROP</th><th scope="col">Review</th></tr></thead>'
        f'<tbody>{rows}</tbody></table></div>'
        '<p class="note">Differences can reflect corrections, timing, definitions, or changes. They do not prove renovation. '
        'MPROP building area and sale-file finished area are different measures and are not compared here.</p>'
    )
    return (
        '<div class="candidate-review">'
        f'<p><strong>Approximate distance:</strong> {html.escape(location)}</p>'
        '<p><strong>Condition:</strong> Not established.</p>'
        f'<p class="note">Sale/current checks: {item["record_disagreement_count"]} differing; '
        f'{item["unresolved_record_count"]} unresolved. Agreement does not verify condition.</p>'
        + render_disclosure('Location sources and sale/current checks', details, 'review-details') + '</div>'
    )


def render_review_overview(review):
    """Give the subject an explicit unresolved condition state and a printable evidence checklist."""
    questions = ''.join(f'<li>{html.escape(question)}</li>' for question in review["questions"])
    sources = ' · '.join(f'<a href="{html.escape(source["url"], quote=True)}">{html.escape(source["title"])}</a>' for source in review["sources"])
    property_source = review["record_sources"]["mprop"]
    return (
        '<p><strong>Subject condition: Not established.</strong> The selected public records do not verify maintenance, interior quality, or sale-era condition.</p>'
        f'<p>Distances available for {review["available_distance_count"]} of {review["displayed_count"]} displayed comparisons. '
        'Distances and record checks appear on each comparison card; physical eligibility and ranking are unchanged.</p>'
        + render_location_source(review["subject_location"], "Subject location")
        + f'<p class="note">Physical record source last modified: {html.escape(property_source["resource_last_modified"])}; '
        f'retrieved (UTC): {html.escape(property_source["retrieved_at_utc"])}. Assessment years are shown with the recorded facts.</p>'
        '<h3>Evidence still needed</h3>'
        f'<ol class="review-questions">{questions}</ol>'
        '<p class="note">These questions remain open. This report has not inspected either home and does not save new observations or calculate a condition score.</p>'
        f'<p class="note">Sources: {sources}. Legacy violation/raze fields are documented as unmaintained and are not used as condition evidence.</p>'
    )
