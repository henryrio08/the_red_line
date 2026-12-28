"""Summarize a defined historical HMDA product by reported tract, not current quotes."""

import argparse
import csv
import json
import re
import tempfile
from collections import Counter, defaultdict
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from pathlib import Path
from statistics import median

from hmda import (COHORT_ID, COHORT_REQUIRED_COLUMNS, COUNTY, DEFAULT_CSV, PROJECT_ROOT, YEAR,
                  check_columns, check_output_paths, check_row, file_sha256, has_usable_tract, is_cohort_member)


DEFAULT_LOCAL_RATES = PROJECT_ROOT/'data/processed/local_mortgage_rates'
RATE_COHORT_ID = 'milwaukee_2024_conforming_conventional_30_year_fixed_originations_v1'
PRODUCT_FILTERS = (
    ('originated','action_taken','1'), ('conventional','loan_type','1'),
    ('conforming','conforming_loan_limit','C'), ('one_unit','total_units','1'),
    ('thirty_year','loan_term','360'), ('fixed_rate','intro_rate_period','NA'),
    ('not_negative_amortization','negative_amortization','2'),
    ('not_interest_only','interest_only_payment','2'), ('not_balloon','balloon_payment','2'),
    ('no_other_nonamortizing_features','other_nonamortizing_features','2'),
)
RATE_COLUMNS = COHORT_REQUIRED_COLUMNS | {field for _,field,_ in PRODUCT_FILTERS} | {'interest_rate'}
SOURCE_URL = 'https://ffiec.cfpb.gov/documentation/publications/loan-level-datasets/lar-data-fields/'
SCOPE_NOTE = ('2024 reported originated loans in one defined product group, unweighted by loan amount. '
              'These are historical tract summaries, not current neighborhood quotes, APRs, risk-adjusted comparisons or findings of discrimination.')


def reported_rate(raw):
    """Keep missing/exempt/NA separate from real zero and invalid/nonfinite values."""
    if raw == '': return 'missing', None
    if raw == 'Exempt': return 'exempt', None
    if raw == 'NA': return 'not_applicable', None
    try:
        value = Decimal(raw)
    except InvalidOperation:
        return 'invalid_or_out_of_range', None
    if not value.is_finite() or not 0 <= value <= 100:
        return 'invalid_or_out_of_range', None
    return 'reported', value


def summarize_group(values, statuses, minimum):
    """Hide unstable means/medians below the explicit project display threshold."""
    count = len(values)
    enough = count >= minimum
    return {'n_product_records':sum(statuses.values()), 'n_reported_rates':count,
            'rate_states':{key:statuses[key] for key in ('reported','missing','exempt','not_applicable','invalid_or_out_of_range')},
            'display_status':'enough_data' if enough else 'low_count' if count else 'no_reported_rates',
            'mean_percent':format(sum(values)/count, '.3f') if enough else None,
            'median_percent':format(median(values), '.3f') if enough else None}


def summarize_local_rates(source, minimum=20):
    """Audit first exclusions and reconcile county/tract/unlocated historical records."""
    if type(minimum) is not int or minimum < 1:
        raise ValueError('Use a positive integer historical-rate display minimum')
    source_hash = file_sha256(source)
    exclusions = Counter(); excluded_values = defaultdict(Counter); county_values = []; county_states = Counter()
    tract_values, tract_states = defaultdict(list), defaultdict(Counter)
    unlocated_values, unlocated_states = [], Counter()
    source_rows, baseline_decisions = 0, 0
    with source.open(encoding='utf-8-sig', newline='') as file:
        reader = csv.DictReader(file); check_columns(reader.fieldnames, RATE_COLUMNS)
        for row in reader:
            check_row(row, reader.line_num); source_rows += 1
            if not is_cohort_member(row):
                exclusions['outside_baseline_decisions'] += 1
                continue
            baseline_decisions += 1
            for reason, field, accepted in PRODUCT_FILTERS:
                if row[field] != accepted:
                    exclusions[reason] += 1
                    excluded_values[reason][row[field]] += 1
                    break
            else:
                state, value = reported_rate(row['interest_rate'])
                county_states[state] += 1
                located = has_usable_tract(row['census_tract'])
                states = tract_states[row['census_tract']] if located else unlocated_states
                values = tract_values[row['census_tract']] if located else unlocated_values
                states[state] += 1
                if value is not None:
                    county_values.append(value); values.append(value)
    if file_sha256(source) != source_hash:
        raise ValueError('HMDA input changed during rate summarization; no summary published')
    county = summarize_group(county_values, county_states, minimum)
    tracts = [{'geoid':key, **summarize_group(tract_values[key], states, minimum)} for key,states in sorted(tract_states.items())]
    unlocated = summarize_group(unlocated_values, unlocated_states, minimum)
    if (sum(exclusions.values())+county['n_product_records'] != source_rows
            or sum(row['n_product_records'] for row in tracts)+unlocated['n_product_records'] != county['n_product_records']
            or sum(row['n_reported_rates'] for row in tracts)+unlocated['n_reported_rates'] != county['n_reported_rates']):
        raise ValueError('Historical-rate counts did not reconcile')
    return {'format_version':1,'cohort_id':RATE_COHORT_ID,'baseline_cohort_id':COHORT_ID,'year':YEAR,'county_code':COUNTY,
            'source_filename':source.name,'source_sha256':source_hash,'source_rows':source_rows,
            'baseline_decisions':baseline_decisions,'first_exclusions':dict(exclusions),
            'excluded_product_values':{reason:dict(values) for reason,values in excluded_values.items()},
            'product_filters':[{'name':name,'field':field,'accepted':value} for name,field,value in PRODUCT_FILTERS],
            'minimum_reported_rates':minimum,'county':county,'unlocated':unlocated,'tracts':tracts,
            'scope_note':SCOPE_NOTE,'source_documentation':SOURCE_URL,
            'quality_note':'Rates are percentages, not fractions or APRs. Numeric values outside 0–100 are excluded by this project quality rule. Zero is a reported value. Low-count rates are absent from both the table and its audit.',
            'geography_note':'Reported 2020 census tract IDs with county/syntax checks; these are not named neighborhoods or parcel-to-tract assignments.'}


def build_local_rates(source=DEFAULT_CSV, root=DEFAULT_LOCAL_RATES, minimum=20):
    """Publish a complete immutable summary and checksum pointer after all checks pass."""
    check_output_paths([source], [root/'latest.json'])
    summary = summarize_local_rates(source, minimum)
    created = datetime.now(timezone.utc)
    key = created.strftime('%Y%m%dT%H%M%S%fZ')
    summary.update(snapshot_id=key, generated_at_utc=created.isoformat())
    raw = (json.dumps(summary, indent=2, sort_keys=True, allow_nan=False)+'\n').encode('utf-8')
    root.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='.local-rates-', dir=root) as directory:
        staged = Path(directory)/key; staged.mkdir()
        path = staged/'summary.json'; path.write_bytes(raw)
        identity = file_sha256(path)
        staged.rename(root/key)
        pointer = Path(directory)/'latest.json'
        pointer.write_text(json.dumps({'snapshot_id':key,'summary_sha256':identity})+'\n', encoding='utf-8')
        pointer.replace(root/'latest.json')
    return summary


def load_local_rates(source=DEFAULT_CSV, root=DEFAULT_LOCAL_RATES):
    """Verify saved content, fixed cohort identity and the still-matching local raw input."""
    pointer = json.loads((root/'latest.json').read_text(encoding='utf-8'))
    key = pointer.get('snapshot_id') if isinstance(pointer, dict) else None
    if not isinstance(key, str) or not re.fullmatch(r'[0-9]{8}T[0-9]{12}Z', key):
        raise ValueError('Invalid historical-rate summary pointer')
    path = root/key/'summary.json'
    if file_sha256(path) != pointer.get('summary_sha256'):
        raise ValueError('Historical-rate summary bytes do not match their audit')
    summary = json.loads(path.read_bytes())
    if not isinstance(summary, dict) or (summary.get('format_version'),summary.get('cohort_id'),summary.get('year'),summary.get('snapshot_id')) != (1,RATE_COHORT_ID,YEAR,key):
        raise ValueError('Historical-rate summary does not match the fixed product contract')
    if summary.get('source_sha256') != file_sha256(source):
        raise ValueError('HMDA input changed; rebuild historical local rates before displaying them')
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input', type=Path, default=DEFAULT_CSV)
    parser.add_argument('--output-dir', type=Path, default=DEFAULT_LOCAL_RATES)
    parser.add_argument('--minimum', type=int, default=20)
    args = parser.parse_args()
    try:
        summary = build_local_rates(args.input,args.output_dir,args.minimum)
        print(f'2024 historical rate product: {summary["county"]}\n{SCOPE_NOTE}')
    except (OSError,ValueError) as error:
        parser.exit(1,f'Could not summarize historical local rates: {error}\n')


if __name__ == '__main__': main()
