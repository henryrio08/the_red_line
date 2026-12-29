"""Describe latest-per-parcel transfer observations without inferring priced sales."""

import csv
import re
from collections import Counter
from datetime import date

from property_sources import normalize_taxkey, site_address


DICTIONARY_URL = 'https://city.milwaukee.gov/ImageLibrary/Public/GIS/MMDocumentation/MPROP_Documentation.pdf'
DATE_NOTE = ('The current API supplies calendar dates; the city dictionary documents year/month precision. '
             'Display months only. No confirmed transaction day or recording date is inferred.')
LIMITS = ('Latest conveyance per current parcel, not a complete transaction history. A transfer can be a gift, '
          'inheritance, foreclosure or correction. No sale price or market-sale status is supplied. '
          'Source updates and newly observed records do not mean sold today.')


def conveyance_date(raw, cutoff):
    """Accept only explicit ISO dates/midnight timestamps; never guess a two-digit year."""
    if not isinstance(raw, str) or not raw.strip():
        return None, 'missing'
    value = raw.strip()
    if not re.fullmatch(r'[0-9]{4}-[0-9]{2}-[0-9]{2}(?: 00:00:00)?', value):
        return None, 'invalid'
    try:
        parsed = date.fromisoformat(value[:10])
    except ValueError:
        return None, 'invalid'
    return parsed, 'future' if parsed > cutoff else 'accepted'


def read_conveyances(path, cutoff):
    """Retain raw date/type and reject duplicate parcel keys rather than inventing event IDs."""
    rows, seen = [], set()
    with path.open(encoding='utf-8', newline='') as file:
        for raw in csv.DictReader(file):
            key = normalize_taxkey(raw['TAXKEY'])
            if key != raw['TAXKEY'] or key in seen:
                raise ValueError('Transfer observations require distinct exact parcel taxkeys')
            seen.add(key)
            parsed, state = conveyance_date(raw['CONVEY_DATE'], cutoff)
            rows.append({'taxkey':key, 'address':site_address(raw), 'raw_date':raw['CONVEY_DATE'],
                         'raw_type':raw['CONVEY_TYPE'], 'date_status':state,
                         'source_calendar_date':parsed.isoformat() if parsed else None,
                         'conveyance_month':parsed.strftime('%Y-%m') if parsed else None})
    return rows


def profile_conveyances(path, cutoff):
    """Partition all rows at the frozen retrieval cutoff, preserving anomalies for review."""
    rows = read_conveyances(path, cutoff)
    counts = Counter(row['date_status'] for row in rows)
    months = Counter(row['conveyance_month'] for row in rows if row['date_status'] == 'accepted')
    future = [{'taxkey':row['taxkey'], 'source_calendar_date':row['source_calendar_date']}
              for row in rows if row['date_status'] == 'future']
    return {'cutoff_date':cutoff.isoformat(), 'row_count':len(rows),
            'date_counts':{state:counts[state] for state in ('accepted','missing','invalid','future')},
            'accepted_month_counts':dict(sorted(months.items())),
            'latest_accepted_month':max(months, default=None), 'future_dated_rows':future,
            'invalid_examples':[row for row in rows if row['date_status'] == 'invalid'][:20],
            'type_counts':dict(sorted(Counter(row['raw_type'] for row in rows).items())),
            'dictionary_url':DICTIONARY_URL, 'date_note':DATE_NOTE, 'limits':LIMITS}


def watch_rows(path, cutoff, query='', limit=20):
    """Filter accepted observations locally; sort by documented month, then parcel key."""
    if not isinstance(query, str) or len(query) > 100 or type(limit) is not int or not 1 <= limit <= 100:
        raise ValueError('Use a transfer search of up to 100 characters and a bounded result count')
    query = query.strip().casefold()
    rows = [row for row in read_conveyances(path, cutoff) if row['date_status'] == 'accepted'
            and query in (row['taxkey']+' '+(row['address'] or '')).casefold()]
    rows.sort(key=lambda row:row['taxkey'])
    rows.sort(key=lambda row:row['conveyance_month'], reverse=True)
    return rows[:limit], len(rows)
