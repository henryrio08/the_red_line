"""Accumulate selected state-price observations without electing an unverified current version."""

import copy
import hashlib
import json
import re
import tempfile
from collections import Counter
from datetime import date
from pathlib import Path

from hmda import file_sha256
from import_retr import review_flags, source_date


HISTORY_NOTE = ('Accumulated observations from locally acquired public XML exports. Remote downloading is not '
                'automated. County/document references group source observations, not authenticated transactions '
                'or amendment versions. Conflicts stay unresolved; no newest-file winner, deletions or parcel-price allocations are inferred.')


def record_signature(record):
    """Identify selected source content while ignoring date-cutoff labels and parcel ordering."""
    content = copy.deepcopy(record)
    content.pop('review_flags',None)
    for name in ('recorded_date','conveyance_date'):
        content[name].pop('state',None)
    content['parcels'].sort(key=lambda p:(p['municipality_code'],p['raw_parcel_number']))
    return hashlib.sha256(json.dumps(content,sort_keys=True,allow_nan=False).encode('utf-8')).hexdigest()


def history_records(history):
    """Expose every observed version with recalculated cutoff labels and explicit conflicts."""
    cutoff = date.fromisoformat(history['cutoff_date'])
    records = []
    for group in history['groups']:
        conflict = len(group['variants']) > 1
        for variant in group['variants']:
            row = copy.deepcopy(variant['record'])
            for name in ('recorded_date','conveyance_date'):
                row[name] = source_date(row[name]['raw'],cutoff)
            row['review_flags'] = review_flags(row)
            if conflict:row['review_flags'].append('unresolved source versions; no current version selected')
            row['observation_id'] = variant['signature']
            row['first_observed_at_utc'] = variant['first_observed_at_utc']
            row['supporting_source_count'] = len(variant['source_hashes'])
            records.append(row)
    return records


def merge_observations(previous, batches, now):
    """Add source observations, retaining all prior groups/versions despite partial or older exports."""
    history = copy.deepcopy(previous) if previous else {'groups':[],'sources':[]}
    groups = {(g['county_code'],g['document_number']):g for g in history['groups']}
    sources = {s['source_xml_sha256'] for s in history['sources']}
    counts = {'new_groups':0,'new_variants':0,'same_observations':0,'new_sources':0}
    for source, records in batches:
        digest = source['source_xml_sha256']
        if digest in sources:continue
        history['sources'].append({**source,'first_observed_at_utc':now.isoformat()})
        sources.add(digest);counts['new_sources'] += 1
        for row in records:
            identity = (row['county_code'],row['document_number'])
            signature = record_signature(row)
            if identity not in groups:
                group = {'county_code':identity[0],'document_number':identity[1],'variants':[]}
                history['groups'].append(group);groups[identity] = group
                counts['new_groups'] += 1
            group = groups[identity]
            matches = [v for v in group['variants'] if v['signature'] == signature]
            if matches:
                matches[0]['source_hashes'].append(digest)
                counts['same_observations'] += 1
            else:
                if group['variants']:counts['new_variants'] += 1
                group['variants'].append({'signature':signature,'record':copy.deepcopy(row),
                    'first_observed_at_utc':now.isoformat(),'source_hashes':[digest]})
    advanced = bool(previous and previous['cutoff_date'] != now.date().isoformat())
    history['groups'].sort(key=lambda g:(g['county_code'],g['document_number']))
    history.update(format_version=1,dataset='wi_public_retr_observations_v1',
                   snapshot_id=now.strftime('%Y%m%dT%H%M%S%fZ'),built_at_utc=now.isoformat(),
                   cutoff_date=now.date().isoformat(),previous_snapshot_id=previous['snapshot_id'] if previous else None,
                   scope_note=HISTORY_NOTE,change_counts=counts,cutoff_advanced=advanced)
    rows = history_records(history)
    prices = Counter(row['sale_price']['state'] for row in rows)
    history.update(return_group_count=len(groups),observation_count=len(rows),source_count=len(sources),
        unresolved_groups=sum(len(g['variants']) > 1 for g in history['groups']),
        parcel_observation_count=sum(len(row['parcels']) for row in rows),
        price_states={state:prices[state] for state in ('positive','zero','missing','invalid')})
    return history, bool(counts['new_sources'] or advanced)


def save_history(history, root):
    """Atomically publish a complete history version and checksum pointer, retaining old versions."""
    directory = root/'automatic';directory.mkdir(parents=True,exist_ok=True)
    key = history['snapshot_id']
    with tempfile.TemporaryDirectory(prefix='.history-',dir=directory) as name:
        staged = Path(name)/key;staged.mkdir()
        path = staged/'observations.json'
        path.write_text(json.dumps(history,indent=2,sort_keys=True,allow_nan=False)+'\n',encoding='utf-8')
        digest = file_sha256(path)
        staged.rename(directory/key)
        pointer = Path(name)/'latest.json'
        pointer.write_text(json.dumps({'snapshot_id':key,'history_sha256':digest})+'\n',encoding='utf-8')
        pointer.replace(directory/'latest.json')
    return directory/key/'observations.json'


def load_history(root):
    """Reject invalid pointers/changed history before reading or extending accumulated observations."""
    directory = root/'automatic'
    pointer = json.loads((directory/'latest.json').read_text(encoding='utf-8'))
    key = pointer.get('snapshot_id') if isinstance(pointer,dict) else None
    if not isinstance(key,str) or not re.fullmatch(r'[0-9]{8}T[0-9]{12}Z',key):
        raise ValueError('Invalid automatic state-price history pointer')
    path = directory/key/'observations.json'
    if file_sha256(path) != pointer.get('history_sha256'):
        raise ValueError('Automatic state-price history does not match its audit')
    history = json.loads(path.read_bytes())
    if not isinstance(history,dict) or (history.get('format_version'),history.get('dataset'),history.get('snapshot_id')) != (1,'wi_public_retr_observations_v1',key):
        raise ValueError('Unsupported automatic state-price history contract')
    return path,history
