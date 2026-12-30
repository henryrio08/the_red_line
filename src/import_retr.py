"""Import a manually downloaded Wisconsin public RETR XML report, without owner fields."""

import argparse
import hashlib
import json
import re
import tempfile
from collections import Counter
from datetime import date, datetime, timezone
from decimal import Decimal
from pathlib import Path
from xml.etree import ElementTree as ET

from hmda import PROJECT_ROOT, check_output_paths, file_sha256
from property_sources import normalize_taxkey


DEFAULT_RETR = PROJECT_ROOT/'reports/app/state_sales'
NAMESPACE = 'http://www.w3.org/2001/XMLSchema'
NS = {'x':NAMESPACE}
SOURCE_URL = 'https://tap.revenue.wi.gov/RETRSearch'
MAX_BYTES = 20*1024*1024
DOCUMENT_FIELDS = ('DocumentType','ConveyanceType','GrantorGranteeRelationship','Ownership','RightsRetained')
SCOPE_NOTE = ('Manually selected public RETR export, not an automatic or complete live sales feed. '
              'Prices are reported whole-return amounts, never allocated to individual parcels. '
              'No arm’s-length status, fair value or publication-delay guarantee is inferred.')


def field(parent, path, optional=False):
    """Require exactly one selected leaf; reject ambiguity rather than taking the first value."""
    matches = parent.findall('/'.join('x:'+part for part in path.split('/')), NS)
    if not matches and optional:
        return ''
    if len(matches) != 1 or len(matches[0]):
        raise ValueError('State export has missing, repeated or structured field: '+path)
    value = matches[0].text or ''
    if len(value) > 1000:
        raise ValueError('State export field is too long: '+path)
    return value


def source_date(raw, cutoff):
    """Read the export schema's MM-DD-YYYY dates with a frozen import cutoff."""
    if not raw.strip():
        return {'raw':raw,'value':None,'state':'missing'}
    value = None
    if re.fullmatch(r'[0-9]{2}-[0-9]{2}-[1-9][0-9]{3}', raw):
        try:
            value = date(int(raw[6:]),int(raw[:2]),int(raw[3:5]))
        except ValueError:
            pass
    return {'raw':raw,'value':value.isoformat() if value else None,
            'state':'invalid' if value is None else 'future' if value > cutoff else 'accepted'}


def source_amount(raw):
    """Keep absent, explicit zero, positive and unsupported amounts separate using exact decimals."""
    if not raw.strip():
        return {'raw':raw,'amount':None,'state':'missing'}
    if not re.fullmatch(r'[0-9]{1,16}(?:\.[0-9]{1,2})?', raw):
        return {'raw':raw,'amount':None,'state':'invalid'}
    amount = Decimal(raw)
    return {'raw':raw,'amount':format(amount,'.2f'),'state':'zero' if amount == 0 else 'positive'}


def review_flags(row):
    """Recompute review labels from selected values, including their current frozen date states."""
    flags = []
    recorded, conveyed, price, parcels = (row[key] for key in ('recorded_date','conveyance_date','sale_price','parcels'))
    for name, value in (('recording date',recorded),('conveyance date',conveyed)):
        if value['state'] != 'accepted':flags.append(value['state']+' '+name)
    if recorded['value'] and conveyed['value'] and recorded['value'] < conveyed['value']:
        flags.append('recording date precedes conveyance date')
    if price['state'] != 'positive':flags.append(price['state']+' reported sale price')
    if len(parcels) > 1:flags.append('multiple parcels; whole-return price only')
    if not all(parcel['in_city_scope'] for parcel in parcels):flags.append('includes parcels outside City of Milwaukee scope')
    if any(parcel['part_transferred'] != 'ALL' for parcel in parcels):flags.append('partial or unconfirmed parcel extent')
    if any(not parcel['property_use_type'] for parcel in parcels):flags.append('property use not reported')
    for name, expected in (('ConveyanceType','SALE'),('GrantorGranteeRelationship','NONE'),
                           ('Ownership','FULL'),('RightsRetained','NONE')):
        if row['document_codes'][name] != expected:flags.append(name+': '+(row['document_codes'][name] or 'missing'))
    if row['exemption_code']:flags.append('fee exemption: '+row['exemption_code'])
    return flags


def parse_export(raw, cutoff):
    """Project the checked public XML shape into returns with complete parcel lists and no names."""
    if not isinstance(raw, bytes) or not 0 < len(raw) <= MAX_BYTES:
        raise ValueError('Use a nonempty public RETR XML export of at most 20 MiB')
    try:
        text = raw.decode('utf-8-sig')
        if re.search(r'<!\s*(?:DOCTYPE|ENTITY)',text,re.IGNORECASE):
            raise ValueError('State XML must not contain document types or entities')
        root = ET.fromstring(text)
    except (UnicodeError, ET.ParseError) as error:
        raise ValueError('Use a valid UTF-8 public RETR XML report, not CSV or a filing schema') from error
    if root.tag != '{'+NAMESPACE+'}Returns' or not 1 <= len(root) <= 10000:
        raise ValueError('Unsupported or empty public RETR export structure')
    if sum(1 for _ in root.iter()) > 250000:
        raise ValueError('State XML contains too many elements; export a smaller selection')
    records, seen = [], set()
    for item in root:
        if item.tag != '{'+NAMESPACE+'}Return':
            raise ValueError('Unsupported public RETR report row')
        county = field(item,'County/CountyCode')
        document = field(item,'County/DocumentNumber')
        if not re.fullmatch(r'[0-9]{2}',county) or not document.strip() or len(document) > 80:
            raise ValueError('State export needs a county code and document number')
        identity = (county,document)
        if identity in seen:
            raise ValueError('Repeated county/document identity; review versions or amendments before import')
        seen.add(identity)
        containers = item.findall('x:Parcels',NS)
        if len(containers) != 1 or not 1 <= len(containers[0]) <= 2000:
            raise ValueError('State return needs a bounded complete parcel list')
        parcels, parcel_keys = [], set()
        for parcel in containers[0]:
            if parcel.tag != '{'+NAMESPACE+'}Parcel':
                raise ValueError('Unsupported state parcel structure')
            municipality, raw_key = field(parcel,'Municipality'), field(parcel,'ParcelNumber')
            if not re.fullmatch(r'[0-9]{3}',municipality) or not raw_key.strip():
                raise ValueError('State parcel needs a municipality code and parcel identifier')
            city = county == '40' and municipality == '251'
            key = normalize_taxkey(raw_key) if city else None
            parcel_identity = (municipality,key or raw_key)
            if parcel_identity in parcel_keys:
                raise ValueError('Repeated parcel inside a return; no price allocation inferred')
            parcel_keys.add(parcel_identity)
            parcels.append({'municipality_code':municipality,'raw_parcel_number':raw_key,'taxkey':key,
                            'in_city_scope':city,'address':field(parcel,'PhysicalPropertyAddress'),
                            'part_transferred':field(parcel,'PartOfParcelTransferred',optional=True),
                            'property_type':field(parcel,'PropertyType'),'property_use_type':field(parcel,'PropertyUseType',optional=True),
                            'unit_count':field(parcel,'UnitCount',optional=True)})
        recorded = source_date(field(item,'County/RecordedDate'),cutoff)
        conveyed = source_date(field(item,'Document/ConveyanceDate'),cutoff)
        price = source_amount(field(item,'Fee/SalePrice'))
        estimated = source_amount(field(item,'Fee/EstimatedValue'))
        codes = {name:field(item,'Document/'+name) for name in DOCUMENT_FIELDS}
        exemption = field(item,'Fee/Exemption',optional=True)
        record = {'county_code':county,'document_number':document,'recorded_date':recorded,
                        'conveyance_date':conveyed,'sale_price':price,'estimated_value':estimated,
                        'document_codes':codes,'exemption_code':exemption,'parcels':parcels}
        record['review_flags'] = review_flags(record)
        records.append(record)
    return records


def import_export(source, root=DEFAULT_RETR, scope='Unspecified manual selection'):
    """Publish a new owner-free selected snapshot after parsing; preserve earlier imports on failure."""
    if not isinstance(scope,str) or not scope.strip() or len(scope) > 500:
        raise ValueError('Describe the manual export selection in 1–500 characters')
    check_output_paths([source],[root/'latest.json'])
    with source.open('rb') as file:
        raw = file.read(MAX_BYTES+1)
    now = datetime.now(timezone.utc)
    records = parse_export(raw,now.date())
    key = now.strftime('%Y%m%dT%H%M%S%fZ')
    counts = Counter(row['sale_price']['state'] for row in records)
    snapshot = {'format_version':1,'dataset':'wi_public_retr_xml_v1','snapshot_id':key,
                'imported_at_utc':now.isoformat(),'cutoff_date':now.date().isoformat(),
                'source_url':SOURCE_URL,'source_xml_sha256':hashlib.sha256(raw).hexdigest(),
                'source_size_bytes':len(raw),'declared_selection':scope,'return_count':len(records),
                'parcel_count':sum(len(row['parcels']) for row in records),
                'price_states':{state:counts[state] for state in ('positive','zero','missing','invalid')},
                'date_states':{name:dict(Counter(row[name]['state'] for row in records))
                               for name in ('recorded_date','conveyance_date')},
                'scope_note':SCOPE_NOTE,
                'provenance_note':'Original XML is not copied. Only selected fields are stored; names, mailing addresses, agents and financing are omitted. Import time is not download time or a source publication timestamp. Selection is stated by the importer, not certified by the export.',
                'identity_note':'County/document groups are source references, not authenticated transaction/version IDs. Duplicate groups are rejected; each import is a separate selection, not an incremental event ledger.',
                'records':records}
    return save_import(snapshot,root)


def save_import(snapshot, root=DEFAULT_RETR):
    """Atomically publish one complete selected snapshot and its checksum pointer."""
    key = snapshot['snapshot_id']
    if not isinstance(key,str) or not re.fullmatch(r'[0-9]{8}T[0-9]{12}Z',key):
        raise ValueError('Invalid state-price snapshot identity')
    root.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='.retr-',dir=root) as directory:
        staged = Path(directory)/key; staged.mkdir()
        path = staged/'selected.json'
        path.write_text(json.dumps(snapshot,indent=2,sort_keys=True,allow_nan=False)+'\n',encoding='utf-8')
        digest = file_sha256(path)
        staged.rename(root/key)
        pointer = Path(directory)/'latest.json'
        pointer.write_text(json.dumps({'snapshot_id':key,'selected_sha256':digest})+'\n',encoding='utf-8')
        pointer.replace(root/'latest.json')
    return root/key/'selected.json', snapshot


def load_import(root=DEFAULT_RETR):
    """Verify an imported selected snapshot without needing or exposing the original owner-bearing XML."""
    pointer = json.loads((root/'latest.json').read_text(encoding='utf-8'))
    key = pointer.get('snapshot_id') if isinstance(pointer,dict) else None
    if not isinstance(key,str) or not re.fullmatch(r'[0-9]{8}T[0-9]{12}Z',key):
        raise ValueError('Invalid state-price snapshot pointer')
    path = root/key/'selected.json'
    if file_sha256(path) != pointer.get('selected_sha256'):
        raise ValueError('Imported state prices do not match their selected-data audit')
    snapshot = json.loads(path.read_bytes())
    if not isinstance(snapshot,dict) or (snapshot.get('format_version'),snapshot.get('dataset'),snapshot.get('snapshot_id')) != (1,'wi_public_retr_xml_v1',key):
        raise ValueError('Unsupported state-price import contract')
    return path,snapshot


def select_records(snapshot, query='', limit=20):
    """Return bounded city observations with accepted dates, keeping whole transactions intact."""
    if not isinstance(query,str) or len(query) > 100 or type(limit) is not int or not 1 <= limit <= 100:
        raise ValueError('Use a state-price filter of up to 100 characters and a bounded limit')
    query = query.strip().casefold()
    rows = []
    for row in snapshot['records']:
        if not any(p['in_city_scope'] for p in row['parcels']):continue
        if row['recorded_date']['state'] != 'accepted' or row['conveyance_date']['state'] != 'accepted':continue
        haystack = row['document_number']+' '+' '.join((p['taxkey'] or p['raw_parcel_number'])+' '+p['address'] for p in row['parcels'])
        if query in haystack.casefold():rows.append(row)
    rows.sort(key=lambda row:(row['conveyance_date']['value'],row['county_code'],row['document_number']),reverse=True)
    return rows[:limit],len(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input',type=Path,required=True,help='Manually downloaded public XML report (not CSV)')
    parser.add_argument('--output-dir',type=Path,default=DEFAULT_RETR)
    parser.add_argument('--scope',required=True,help='Describe selected records/date window; does not certify completeness')
    args = parser.parse_args()
    try:
        path,snapshot = import_export(args.input,args.output_dir,args.scope)
        print(f'Imported {snapshot["return_count"]} returns / {snapshot["parcel_count"]} parcels: {path}\n{SCOPE_NOTE}')
    except (OSError,ValueError) as error:
        parser.exit(1,f'Could not import public state prices: {error}\n')


if __name__ == '__main__':main()
