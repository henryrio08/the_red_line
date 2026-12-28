"""Validate frozen report inputs and organize factual evidence separately from supplied notes."""

import copy
import hashlib
import json
import math
import re
from datetime import date, datetime, timezone

from comparison_review import METERS_PER_MILE, REVIEW_CRS, record_checks
from property_sources import SOURCES, normalize_taxkey
from sales_periods import sales_definition


NOTES_SCHEMA = {
    'format_version': 1,
    'fields': ['format_version', 'subject_taxkey', 'sales_year', 'purpose', 'observations', 'questions'],
    'observation_fields': ['taxkey', 'observed_on', 'time_context', 'reference', 'statement'],
    'time_contexts': ['at_sale', 'current', 'other'],
    'trim_characters': ''.join(chr(code) for code in range(0x3100) if chr(code).isspace()),
    'limits': {'purpose': 1000, 'observations': 50, 'questions': 25, 'question': 1000, 'reference': 1000, 'statement': 4000},
}


def require(condition, message):
    """Stop an export with an actionable error before publishing any files."""
    if not condition:
        raise ValueError(message)


def validate_report(report):
    """Check the parcel, period, source identities, accounting, and displayed review agree."""
    try:
        require(report['format_version'] == 2, 'Rebuild a current format-version-2 property report first')
        require(isinstance(report['report_sha256'], str) and re.fullmatch('[0-9a-f]{64}', report['report_sha256']), 'Property HTML identity is missing or invalid')
        require(isinstance(report['generated_at_utc'], str) and datetime.fromisoformat(report['generated_at_utc']).utcoffset() is not None,
                'Property report generation time must include its timezone')
        key = normalize_taxkey(report['taxkey'])
        require(key == report['taxkey'] == report['property']['TAXKEY'], 'Report parcel identities disagree')
        period, comparisons, review = report['sales_period'], report['comparison_homes'], report['comparison_review']
        year = period['reporting_year']
        sales_definition(year)
        require(comparisons['format_version'] == review['format_version'] == 1, 'Unsupported comparison/review version')
        require(comparisons['subject_taxkey'] == review['subject_taxkey'] == key, 'Comparison subject does not match report')
        require(comparisons['sales_year'] == comparisons['rules']['sales_year'] == review['sales_year'] == year,
                'Report periods disagree')
        sources = report['sources']
        require(set(sources) == {'mprop', f'sales_{year}'}, 'Report has mismatched annual source identities')
        for name, source in sources.items():
            require(source['dataset'] == name, 'Source dataset label does not match selected period')
            require(source['resource_id'] == SOURCES[name]['resource_id'], 'Source resource does not match the pinned dataset')
            require(isinstance(source['csv_sha256'], str) and re.fullmatch('[0-9a-f]{64}', source['csv_sha256']),
                    'Source CSV identity is missing or invalid')
        inputs = comparisons['inputs']
        require(isinstance(inputs['rules_sha256'], str) and re.fullmatch('[0-9a-f]{64}', inputs['rules_sha256']), 'Comparison rule identity is missing or invalid')
        require(inputs['mprop_csv_sha256'] == sources['mprop']['csv_sha256']
                and inputs['sales_csv_sha256'] == sources[f'sales_{year}']['csv_sha256']
                and review['inputs'] == inputs, 'Comparison/review input identities disagree')
        require(review['record_sources'] == {'mprop': sources['mprop'], 'sales': sources[f'sales_{year}']},
                'Review source versions disagree')
        cutoff = date.fromisoformat(period['as_of_date'])
        require(period['as_of_date'] == comparisons['as_of_date'] == sources[f'sales_{year}']['retrieved_at_utc'][:10],
                'Report sales cutoffs disagree')
        total = comparisons['source_sale_rows']
        outcomes = comparisons['row_outcomes']
        require(all(type(value) is int and value >= 0 for value in outcomes.values()), 'Invalid source-row accounting')
        require(total == sources[f'sales_{year}']['row_count'] == period['observed_sale_rows']
                == len(comparisons['sale_audit']) == sum(outcomes.values()), 'Source-row totals do not reconcile')
        pool = comparisons['candidate_pool']
        require(len(pool) == comparisons['eligible_parcels']
                and sum(len(candidate['eligible_sales']) for candidate in pool) == comparisons['eligible_sale_rows'] == outcomes['eligible'],
                'Eligible comparison totals do not reconcile')
        keys = [candidate['taxkey'] for candidate in pool]
        require(len(set(keys)) == len(keys) and key not in keys, 'Comparison parcel identities repeat or include the subject')
        for rank, candidate in enumerate(pool, 1):
            require(candidate['rank'] == rank and type(candidate['displayed']) is bool
                    and candidate['displayed'] == (rank <= comparisons['rules']['display_limit']), 'Comparison order/display flags disagree')
            require(normalize_taxkey(candidate['taxkey']) == candidate['taxkey'] == candidate['property']['TAXKEY'] == candidate['sale']['taxkey'],
                    'Candidate parcel identities disagree')
            sold = datetime.strptime(candidate['sale']['Sale_date'], '%m/%d/%Y').date()
            require(sold.year == year and sold <= cutoff and candidate['sale_date'] == sold.isoformat(), 'Candidate sale is outside report period/cutoff')
        displayed = [candidate for candidate in pool if candidate['displayed']]
        require(len(displayed) == comparisons['displayed_count'] == review['displayed_count']
                and [item['taxkey'] for item in review['candidates']] == [item['taxkey'] for item in displayed], 'Displayed review set disagrees')
        require(review['subject_condition_status'] == 'not_established', 'Unexpected inferred subject condition')
        require(review['subject_location']['taxkey'] == key, 'Review subject geometry belongs to another parcel')
        require(review['distance_method']['crs'] == REVIEW_CRS
                and review['distance_method']['meters_per_mile'] == METERS_PER_MILE, 'Unsupported distance method')
        for candidate, item in zip(displayed, review['candidates']):
            require(item['physical_rank'] == candidate['rank'] and item['sale_api_row_id'] == candidate['sale']['_id']
                    and item['sale_date'] == candidate['sale_date'] and item['location']['taxkey'] == candidate['taxkey'], 'Review references another sale or rank')
            require(item['condition_status'] == 'not_established' and item['record_checks'] == record_checks(candidate['sale'], candidate['property']),
                    'Review condition/record checks disagree with source facts')
            require(item['record_disagreement_count'] == sum(check['status'] == 'different_recorded_values' for check in item['record_checks'])
                    and item['unresolved_record_count'] == sum(check['status'] == 'not_comparable' for check in item['record_checks']), 'Record-check counts disagree')
            available = item['location']['status'] == review['subject_location']['status'] == 'available'
            if available:
                expected = math.dist(item['location']['point_xy_m'], review['subject_location']['point_xy_m'])
                require(type(item['distance_m']) in {int, float} and math.isfinite(item['distance_m']) and item['distance_m'] >= 0
                        and math.isclose(item['distance_m'], expected, rel_tol=1e-12, abs_tol=1e-8)
                        and math.isclose(item['distance_miles'] * METERS_PER_MILE, expected, rel_tol=1e-12, abs_tol=1e-8), 'Review distance does not match its recorded centers')
            else:
                require(item['distance_m'] is None and item['distance_miles'] is None, 'Unavailable geometry has an invented distance')
        require(review['available_distance_count'] == sum(item['distance_m'] is not None for item in review['candidates']), 'Available-distance count disagrees')
        for sale in report['sales']:
            sold = datetime.strptime(sale['Sale_date'], '%m/%d/%Y').date()
            require(sale['taxkey'] == key and sold.year == year and sold <= cutoff, 'Subject sale is outside parcel/period/cutoff')
        require(report['neighborhood_history']['taxkey'] == key, 'Historical context belongs to another parcel')
        require(isinstance(report['neighborhood_history']['cards'], list), 'Historical context cards are missing')
        return key, year
    except (KeyError, TypeError, AttributeError, OverflowError) as error:
        raise ValueError('Incomplete or malformed property report; rebuild it before export') from error


def read_report(path):
    """Freeze the original JSON/HTML bytes and verify that they are a matching report pair."""
    raw_json = path.read_bytes()
    report = json.loads(raw_json)
    key, year = validate_report(report)
    expected = f'property_{key}' + (f'_sales_{year}' if year != 2024 else '')
    require(path.name == expected + '.json', 'Use the original generated report filename for portable links')
    raw_html = path.with_suffix('.html').read_bytes()
    require(hashlib.sha256(raw_html).hexdigest() == report['report_sha256'], 'Property HTML does not match its JSON audit')
    return report, {path.name: raw_json, path.with_suffix('.html').name: raw_html}


def select_comparisons(report, requested=None):
    """Allow an explicit displayed subset while preserving physical order and omissions."""
    displayed = [candidate for candidate in report['comparison_homes']['candidate_pool'] if candidate['displayed']]
    keys = [candidate['taxkey'] for candidate in displayed]
    if requested is None:
        return displayed, []
    chosen = [normalize_taxkey(key) for key in requested]
    require(chosen and len(set(chosen)) == len(chosen), 'Select distinct displayed comparison taxkeys')
    require(set(chosen) <= set(keys), 'A selected parcel is not in this report\'s displayed comparison set')
    return [candidate for candidate in displayed if candidate['taxkey'] in chosen], [key for key in keys if key not in chosen]


def validate_notes(notes, subject, year, allowed_keys, as_of=None):
    """Validate notes data for both packet import and editor creation without changing it."""
    sales_definition(year)
    subject = normalize_taxkey(subject)
    limits = NOTES_SCHEMA['limits']
    as_of = as_of or datetime.now(timezone.utc).date()
    require(type(as_of) is date, 'Notes validation requires a calendar date')
    require(isinstance(notes, dict) and set(notes) == set(NOTES_SCHEMA['fields']), 'Notes must follow the example schema')
    require(type(notes['format_version']) is int and notes['format_version'] == NOTES_SCHEMA['format_version'] and notes['subject_taxkey'] == subject and type(notes['sales_year']) is int and notes['sales_year'] == year, 'Notes belong to another parcel or sales year')
    require(isinstance(notes['purpose'], str) and 1 <= len(notes['purpose'].strip()) <= limits['purpose'], 'Notes require a purpose of at most 1,000 characters')
    require(isinstance(notes['observations'], list) and len(notes['observations']) <= limits['observations'], 'Use at most 50 observations')
    require(isinstance(notes['questions'], list) and len(notes['questions']) <= limits['questions']
            and all(isinstance(question, str) and 1 <= len(question.strip()) <= limits['question'] for question in notes['questions']), 'Use at most 25 nonempty questions of at most 1,000 characters')
    for observation in notes['observations']:
        require(isinstance(observation, dict) and set(observation) == set(NOTES_SCHEMA['observation_fields']), 'Each observation requires parcel, date, time context, reference and statement')
        require(isinstance(observation['taxkey'], str) and observation['taxkey'] in allowed_keys, 'Observation parcel must be the subject or an included comparison')
        require(isinstance(observation['observed_on'], str), 'Observation date must be YYYY-MM-DD')
        observed = date.fromisoformat(observation['observed_on'])
        require(observed.isoformat() == observation['observed_on'] and observed <= as_of, 'Observation dates must be real, nonfuture YYYY-MM-DD dates')
        require(isinstance(observation['time_context'], str) and observation['time_context'] in NOTES_SCHEMA['time_contexts'], 'Observation time context must be at_sale, current or other')
        for field, limit in (('reference', limits['reference']), ('statement', limits['statement'])):
            require(isinstance(observation[field], str) and 1 <= len(observation[field].strip()) <= limit, f'Observation {field} is empty or too long')
    return notes


def load_notes(path, subject, year, allowed_keys, as_of=None):
    """Read the original notes bytes and apply the shared authoritative validation."""
    raw = path.read_bytes()
    try:
        decoded = json.loads(raw)
    except (UnicodeError, json.JSONDecodeError) as error:
        raise ValueError('Notes must contain a valid JSON document. Check the complete pasted text or selected file.') from error
    notes = validate_notes(decoded, subject, year, allowed_keys, as_of)
    return notes, raw


def packet_data(report, selected, omitted, notes=None):
    """Organize selected facts and separate questions/notes without mutating the full source audit."""
    review = report['comparison_review']
    by_key = {item['taxkey']: item for item in review['candidates']}
    return copy.deepcopy({
        'format_version': 1, 'subject_taxkey': report['taxkey'], 'sales_year': report['sales_period']['reporting_year'],
        'property': report['property'], 'sales': report['sales'], 'sales_period': report['sales_period'],
        'comparisons': [{'candidate': candidate, 'review': by_key[candidate['taxkey']]} for candidate in selected],
        'included_taxkeys': [candidate['taxkey'] for candidate in selected], 'omitted_displayed_taxkeys': omitted,
        'displayed_count': report['comparison_homes']['displayed_count'], 'eligible_parcels': report['comparison_homes']['eligible_parcels'],
        'comparison_status': report['comparison_homes']['status'], 'rules': report['comparison_homes']['rules'],
        'subject_features': report['comparison_homes']['subject_features'],
        'subject_location': review['subject_location'], 'history': report['neighborhood_history'],
        'questions': [question.replace('This report does not save new observations.',
                                      'Supplied notes remain unverified and do not update the source records.')
                      for question in review['questions']],
        'record_sources': report['sources'], 'review_sources': review['sources'],
        'notes': notes, 'notes_status': 'user_supplied_unverified' if notes else 'not_supplied',
        'source_generated_at_utc': report['generated_at_utc'],
    })
