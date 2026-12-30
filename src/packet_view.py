"""Render a concise evidence summary with factual labels, source dates, and open questions."""

import html
from string import Template
from urllib.parse import urlparse

from comparison_view import difference_label
from hmda import PROJECT_ROOT
from property_lookup import number_label
from property_sources import site_address
from review_view import CHECK_LABELS, LOCATION_LABELS, geometry_dates


PACKET_TEMPLATE = PROJECT_ROOT / 'templates/evidence_packet.html'


def source_link(source):
    """Link only web citations; unsupported references remain escaped text."""
    title, url = str(source.get('title', 'Source')), str(source.get('url', ''))
    if urlparse(url).scheme in {'http', 'https'} and urlparse(url).netloc:
        return f'<a href="{html.escape(url, quote=True)}">{html.escape(title)}</a>'
    return html.escape(title + (': ' + url if url else ''))


def render_packet_comparison(entry, subject_location):
    """Keep recorded sale, physical differences, location, and unresolved condition together."""
    candidate, review = entry['candidate'], entry['review']
    features, differences = candidate['features'], candidate['differences']
    feature_labels = [('Building area', 'building_area_sqft', ' sq ft'), ('Year built', 'year_built', ''),
                      ('Bedrooms', 'bedrooms', ''), ('Full baths', 'full_baths', ''), ('Half baths', 'half_baths', ''),
                      ('Lot area', 'lot_area_sqft', ' sq ft')]
    facts = []
    for label, field, suffix in feature_labels:
        value = number_label(str(features[field]), suffix)
        if field == 'year_built': value = str(features[field])
        delta = difference_label(differences[field], suffix or (" years" if field == "year_built" else ""))
        facts.append(f'<div><dt>{html.escape(label)}</dt><dd>{html.escape(value)}'
                     f'<span class="delta">Difference: {html.escape(delta)}</span></dd></div>')
    distance = review['distance_miles']
    if distance is None:
        status = subject_location['status'] if subject_location['status'] != 'available' else review['location']['status']
        location = 'Unavailable: ' + LOCATION_LABELS[status].lower()
    else:
        location = ('less than 0.01' if 0 < distance < .01 else f'{distance:.2f}') + ' mi, approximate straight-line parcel-center separation'
    issues = [check for check in review['record_checks'] if check['status'] != 'same_recorded_value']
    issues_html = ''.join('<li>' + html.escape(f'{check["label"]}: sale file {check["sale_raw"] or "not recorded"}; MPROP {check["current_raw"] or "not recorded"}. {CHECK_LABELS[check["status"]]}.') + '</li>' for check in issues)
    issues_html = '<ul class="record-issues">' + issues_html + '</ul>' if issues else '<p class="note">All five checked sale/current fields agree. This does not verify condition.</p>'
    return (
        f'<article class="comparison" aria-labelledby="packet-comparison-{candidate["rank"]}">'
        f'<h3 id="packet-comparison-{candidate["rank"]}">Physical rank {candidate["rank"]} · {html.escape(site_address(candidate["property"]) or "Address not recorded")}</h3>'
        f'<p class="comparison-price"><strong>{html.escape(number_label(candidate["sale"]["Sale_price"], money=True))}</strong>'
        f'<span>Recorded sale · {html.escape(candidate["sale_date"])}</span></p>'
        f'<p class="comparison-meta">Parcel {html.escape(candidate["taxkey"])} · MPROP assessment year {features["assessment_year"]}</p>'
        '<p class="note">Recorded physical facts · differences from the subject</p>'
        f'<dl class="comparison-facts">{"".join(facts)}</dl>'
        f'<p>Distance: {html.escape(location)}. <strong>Condition: Not established.</strong></p>'
        f'{issues_html}<p class="note">Differing or unresolved records need dated source review; they do not prove renovation. '
        'Sale-file finished area and MPROP building area are different measures.</p></article>'
    )


def render_packet_history(history):
    """Preserve scoped historical text and attribution with safe web citation links."""
    cards = []
    for card in history['cards']:
        items = ''.join(f'<li>{html.escape(item)}</li>' for item in card.get('items', []))
        citations = ''.join('<li>' + source_link(source) + '</li>' for source in card['sources'])
        cards.append('<article class="history-card">'
                     f'<p class="eyebrow">{html.escape(card["scope"])}</p><h3>{html.escape(card["title"])}</h3>'
                     f'<p>{html.escape(card["body"])}</p>' + ('<ul>' + items + '</ul>' if items else '')
                     + '<ul class="history-citations">' + citations + '</ul></article>')
    return ''.join(cards)


def render_packet_notes(notes):
    """Keep user observations and their references explicitly separate from recorded facts."""
    if notes is None:
        return '<p>No user-supplied notes were included.</p>'
    contexts = {'at_sale': 'near the sale (as supplied)', 'current': 'current observation (as supplied)', 'other': 'other time context (as supplied)'}
    observations = ''.join(
        '<li class="observation">'
        f'<p><strong>Parcel {html.escape(item["taxkey"])} · observation {html.escape(item["observed_on"])}</strong><br>{contexts[item["time_context"]]}</p>'
        f'<p>{html.escape(item["statement"])}</p><p class="note">Reference (supplied): {html.escape(item["reference"])}</p></li>'
        for item in notes['observations'])
    return ('<p><strong>User-supplied observations — unverified.</strong> These statements and dates are supplied notes, separate from the city records. '
            'The app has not inspected the homes, opened references, or verified these claims.</p>'
            + ('<ol>' + observations + '</ol>' if observations else '<p>No observations were supplied.</p>'))


def render_packet(data, source_names, generated, template_text=None):
    """Fill an offline print layout, preserving context, omissions, and source identities."""
    property_row, period = data['property'], data['sales_period']
    subject_facts = [('Taxkey', data['subject_taxkey']), ('Assessment year', property_row['YR_ASSMT'] or 'Not recorded'),
                     ('Recorded tax assessment', number_label(property_row['C_A_TOTAL'], money=True)),
                     ('Building area', number_label(property_row['BLDG_AREA'], ' sq ft', zero_missing=True)),
                     ('Year built', number_label(property_row['YR_BUILT'], zero_missing=True).replace(',', '')),
                     ('Lot area', number_label(property_row['LOT_AREA'], ' sq ft', zero_missing=True)),
                     ('Units / bedrooms / full baths / half baths', ' / '.join(number_label(property_row[field]) for field in ('NR_UNITS', 'BEDROOMS', 'BATHS', 'POWDER_ROOMS')))]
    facts = ''.join(f'<div><dt>{html.escape(label)}</dt><dd>{html.escape(value)}</dd></div>' for label, value in subject_facts)
    sales = ''.join(f'<li>{html.escape(row["Sale_date"])} · {html.escape(number_label(row["Sale_price"], money=True))} · {html.escape(row["PropType"])} · source row {html.escape(row["_id"])}</li>' for row in data['sales'])
    sales = '<ul>' + sales + '</ul>' if sales else f'<p>No matching nonfuture subject sales in the selected {data["sales_year"]} file. This does not establish no transfer occurred.</p>'
    selection = (f'{len(data["comparisons"])} included from {data["displayed_count"]} displayed comparisons and {data["eligible_parcels"]:,} eligible other parcels. '
                 'Physical ranks are preserved; the accompanying audit retains the complete candidate pool.')
    if data['omitted_displayed_taxkeys']:
        selection += ' Explicit subset. Omitted displayed taxkeys: ' + ', '.join(data['omitted_displayed_taxkeys']) + '.'
    else:
        selection += ' All displayed comparisons are included.'
    comparisons = ''.join(render_packet_comparison(entry, data['subject_location']) for entry in data['comparisons'])
    if not comparisons:
        reasons = {'subject_unsupported': 'This property type is outside the one-unit residential comparison cohort.',
                   'subject_incomplete': 'Required subject matching fields are unresolved.', 'no_matches': 'No other homes met the declared physical windows.'}
        comparisons = f'<p>{html.escape(reasons.get(data["comparison_status"], "No comparisons were selected."))}</p>'
    rules = data['rules']
    method = (f'City-wide one-unit residential physical matches. Building area ±{rules["building_area_tolerance"]*100:g}%; '
              f'year built ±{rules["year_built_tolerance"]}; bedrooms ±{rules["bedroom_tolerance"]}; full baths ±{rules["full_bath_tolerance"]}; '
              f'half baths ±{rules["half_bath_tolerance"]}; lot area ±{rules["lot_area_tolerance"]*100:g}%. '
              'Rank: relative building area, year built, bedrooms, full baths, half baths, relative lot area, then taxkey. '
              'Distance and price magnitude do not determine rank. Latest eligible sale per parcel; same-date ties use the highest API row ID.')
    questions = ''.join(f'<li>{html.escape(question)}</li>' for question in data['questions'])
    if data['notes']:
        questions += ''.join(f'<li><strong>User question:</strong> {html.escape(question)}</li>' for question in data['notes']['questions'])
    source_rows = []
    for name, source in data['record_sources'].items():
        label = 'City MPROP property records' if name == 'mprop' else f'City valid sales · {data["sales_year"]}'
        source_rows.append(f'<tr><th scope="row">{source_link({"title": label, "url": source.get("catalog_url", "")})}</th>'
                           f'<td>{html.escape(source["resource_last_modified"])}</td><td>{html.escape(source["retrieved_at_utc"])}</td></tr>')
    archive = data['history']['sources'].get('archive')
    if archive:
        source_rows.append(f'<tr><th scope="row">Historical archive · Milwaukee</th><td>Map year {html.escape(str(archive["map_year"]))}; '
                           f'publication modification time not established</td><td>{html.escape(archive["retrieved_at_utc"])}</td></tr>')
    locations = [('Subject parcel', data['subject_location'])] + [(entry['candidate']['taxkey'], entry['review']['location']) for entry in data['comparisons']]
    for label, location in locations:
        source = location['source']
        source_rows.append(f'<tr><th scope="row">{html.escape(label)} geometry</th><td>{html.escape(geometry_dates(source)) if source else LOCATION_LABELS[location["status"]]}</td>'
                           f'<td>{html.escape(source["retrieved_at_utc"]) if source else "Not prepared"}</td></tr>')
    coverage = ('Current-year published file; coverage may be partial.' if period['calendar_status'] == 'current_year_published_file' else 'Past reporting year; the file can still be incomplete or revised.')
    values = {
        'address': site_address(property_row) or 'Site address not recorded', 'taxkey': data['subject_taxkey'],
        'sales_year': str(data['sales_year']), 'generated': generated, 'source_generated': data['source_generated_at_utc'],
        'purpose': data['notes']['purpose'] if data['notes'] else 'Property facts and questions for informed review',
        'purpose_label': 'Purpose (user-supplied)' if data['notes'] else 'Purpose', 'coverage_kind': coverage,
        'source_count': f'{period["observed_sale_rows"]:,}', 'date_start': period['earliest_sale_date'] or 'None recorded',
        'date_end': period['latest_sale_date'] or 'None recorded', 'usable_end': period['latest_nonfuture_sale_date'] or 'None recorded',
        'future_count': str(len(period['future_dated_rows'])), 'cutoff': period['as_of_date'], 'selection': selection, 'method': method,
        'source_html': source_names['html'], 'source_json': source_names['json'],
        'history_checked': data['history'].get('content_checked_on') or 'Not recorded',
    }
    return Template(template_text if template_text is not None else PACKET_TEMPLATE.read_text(encoding='utf-8')).substitute(
        **{key: html.escape(value, quote=True) for key, value in values.items()},
        facts=facts, sales=sales, comparisons=comparisons, history=render_packet_history(data['history']),
        notes=render_packet_notes(data['notes']), questions=questions, source_rows=''.join(source_rows),
        review_citations=' · '.join(source_link(source) for source in data['review_sources']))
