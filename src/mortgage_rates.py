"""Keep an attributed, dated Freddie Mac national benchmark separate from local quotes."""

import argparse
import hashlib
import json
import re
import ssl
import tempfile
from datetime import date, datetime, timezone
from decimal import Decimal
from html.parser import HTMLParser
from pathlib import Path
from urllib.request import Request, urlopen

import certifi

from hmda import PROJECT_ROOT


PMMS_URL = 'https://www.freddiemac.com/pmms'
DEFAULT_RATES = PROJECT_ROOT/'data/raw/mortgage_rates'
RATE_NOTE = 'Freddie Mac PMMS: U.S. weekly application-based averages, not neighborhood or individual borrower quotes.'


class PageText(HTMLParser):
    """Read visible source text without executing or collecting scripts/styles."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts = []
        self.ignored = 0

    def handle_starttag(self, tag, attrs):
        if tag in {'script','style'}: self.ignored += 1

    def handle_endtag(self, tag):
        if tag in {'script','style'} and self.ignored: self.ignored -= 1

    def handle_data(self, data):
        if not self.ignored: self.parts.append(data)


def parse_pmms(raw, as_of=None):
    """Require one explicit publication date and one visible value for each fixed term."""
    as_of = as_of or datetime.now(timezone.utc).date()
    if type(as_of) is not date or not isinstance(raw, bytes) or len(raw) > 2*1024*1024:
        raise ValueError('Invalid PMMS source or calendar cutoff')
    parser = PageText(); parser.feed(raw.decode('utf-8'))
    text = ' '.join(' '.join(parser.parts).split())
    dates = re.findall(r'U\.S\. weekly mortgage rate averages as of (\d{1,2}/\d{1,2}/\d{4})\b', text)
    if len(dates) != 1:
        raise ValueError('PMMS publication-date structure changed; no benchmark published')
    published = datetime.strptime(dates[0], '%m/%d/%Y').date()
    if published > as_of:
        raise ValueError('PMMS source date is in the future')
    rates = {}
    for term in (30,15):
        values = re.findall(rf'\b{term}-year Fixed-Rate Mortgage\s+(\d+(?:\.\d+)?)%', text)
        if len(values) != 1 or not 0 < Decimal(values[0]) < 100:
            raise ValueError(f'PMMS {term}-year structure or value changed; no benchmark published')
        rates[f'fixed_{term}_year'] = values[0]
    return {'as_of_date':published.isoformat(), 'rates_percent':rates}


def fetch_pmms():
    """Retrieve only the official HTTPS page with a bounded response and trusted certificates."""
    request = Request(PMMS_URL, headers={'User-Agent':'TheRedLine/0.1 educational research', 'Accept':'text/html'})
    with urlopen(request, context=ssl.create_default_context(cafile=certifi.where()), timeout=30) as response:
        if 'text/html' not in response.headers.get('Content-Type',''):
            raise ValueError('PMMS did not return its expected HTML page')
        raw = response.read(2*1024*1024+1)
    if len(raw) > 2*1024*1024:
        raise ValueError('PMMS response exceeded the size limit')
    return raw


def load_pmms(root=DEFAULT_RATES):
    """Verify the original page and its parsed fields before exposing a cached benchmark."""
    pointer = json.loads((root/'latest.json').read_text(encoding='utf-8'))
    key = pointer.get('snapshot_id') if isinstance(pointer, dict) else None
    if not isinstance(key, str) or not re.fullmatch(r'[0-9]{8}T[0-9]{12}Z', key):
        raise ValueError('Invalid PMMS snapshot pointer')
    folder = root/key
    metadata = json.loads((folder/'metadata.json').read_text(encoding='utf-8'))
    if not isinstance(metadata, dict) or (metadata.get('format_version'), metadata.get('source_url'), metadata.get('snapshot_id')) != (1, PMMS_URL, key):
        raise ValueError('PMMS snapshot does not match its source contract')
    raw = (folder/'source.html').read_bytes()
    parsed = parse_pmms(raw, date.fromisoformat(metadata['retrieved_at_utc'][:10]))
    if (hashlib.sha256(raw).hexdigest() != metadata.get('source_sha256')
            or any(metadata.get(field) != value for field,value in parsed.items())):
        raise ValueError('PMMS snapshot does not match its original source page')
    return metadata


def download_pmms(root=DEFAULT_RATES, refresh=False, fetch=fetch_pmms):
    """Publish a new benchmark snapshot only after source structure/date/value checks pass."""
    if (root/'latest.json').exists() and not refresh:
        return load_pmms(root)
    raw = fetch()
    retrieved = datetime.now(timezone.utc)
    parsed = parse_pmms(raw, retrieved.date())
    key = retrieved.strftime('%Y%m%dT%H%M%S%fZ')
    metadata = {'format_version':1,'snapshot_id':key,'source_url':PMMS_URL,'publisher':'Freddie Mac',
                'source_sha256':hashlib.sha256(raw).hexdigest(), 'retrieved_at_utc':retrieved.isoformat(),
                'scope_note':RATE_NOTE, **parsed}
    root.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='.pmms-', dir=root) as directory:
        staged = Path(directory)/key; staged.mkdir()
        (staged/'source.html').write_bytes(raw)
        (staged/'metadata.json').write_text(json.dumps(metadata, indent=2)+'\n', encoding='utf-8')
        staged.rename(root/key)
        pointer = Path(directory)/'latest.json'
        pointer.write_text(json.dumps({'snapshot_id':key})+'\n', encoding='utf-8')
        pointer.replace(root/'latest.json')
    return load_pmms(root)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output-dir', type=Path, default=DEFAULT_RATES)
    parser.add_argument('--refresh', action='store_true')
    args = parser.parse_args()
    try:
        result = download_pmms(args.output_dir, args.refresh)
        print(f'PMMS as of {result["as_of_date"]}: {result["rates_percent"]}\n{RATE_NOTE}\nRetrieved: {result["retrieved_at_utc"]}')
    except (OSError, ValueError, KeyError) as error:
        parser.exit(1, f'Could not obtain the national benchmark: {error}\n')


if __name__ == '__main__':
    main()
