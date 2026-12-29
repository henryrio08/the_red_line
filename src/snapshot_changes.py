"""Reconcile two verified versions without calling newly observed rows new sales."""

import argparse
import csv
import json
import tempfile
from datetime import datetime, timezone
from pathlib import Path

from download_properties import DEFAULT_SNAPSHOTS, load_snapshot
from hmda import PROJECT_ROOT
from property_sources import SOURCES, normalize_taxkey


def indexed_rows(path, key_field):
    """Reject ambiguous keys instead of silently losing duplicate source rows."""
    rows = {}
    with path.open(encoding='utf-8', newline='') as file:
        for row in csv.DictReader(file):
            key = row[key_field]
            if not key or key in rows:
                raise ValueError(f'Source comparison requires distinct nonempty {key_field} keys')
            if key_field == 'TAXKEY' and normalize_taxkey(key) != key:
                raise ValueError('Source parcel keys changed format')
            if key_field == '_id' and (not key.isdecimal() or int(key) < 1):
                raise ValueError('Invalid sales API row identity')
            rows[key] = row
    return rows


def compare_snapshots(dataset, before_id, after_id, root=DEFAULT_SNAPSHOTS):
    """Record additions/removals/revisions by explicit identity within one pinned resource."""
    before_path, before = load_snapshot(dataset, root, before_id)
    after_path, after = load_snapshot(dataset, root, after_id)
    if before['snapshot_id'] > after['snapshot_id']:
        raise ValueError('The before snapshot must precede the after snapshot')
    key_field = 'TAXKEY' if dataset in {'mprop','conveyances'} else '_id'
    left, right = indexed_rows(before_path, key_field), indexed_rows(after_path, key_field)
    fields = [field for field in SOURCES[dataset]['fields'] if field != '_id']
    added = [{'key':key,'record':right[key]} for key in sorted(right.keys()-left.keys())]
    removed = [{'key':key,'record':left[key]} for key in sorted(left.keys()-right.keys())]
    changed, unchanged = [], 0
    for key in sorted(left.keys() & right.keys()):
        differences = [field for field in fields if left[key][field] != right[key][field]]
        if differences:
            changed.append({'key':key, 'fields':differences, 'before':left[key], 'after':right[key]})
        else:
            unchanged += 1
    identity_fields = ('snapshot_id','csv_sha256','row_count','resource_id','resource_last_modified','retrieved_at_utc')
    return {'format_version':1, 'dataset':dataset, 'created_at_utc':datetime.now(timezone.utc).isoformat(),
            'identity_field':key_field, 'before':{field:before[field] for field in identity_fields},
            'after':{field:after[field] for field in identity_fields},
            'counts':{'added':len(added),'removed':len(removed),'changed':len(changed),'unchanged':unchanged},
            'added':added,'removed':removed,'changed':changed,
            'interpretation':('Parcel revisions match exact taxkeys; API row renumbering is ignored. Transfer-field revisions may be corrections and are not verified new transactions.' if key_field == 'TAXKEY' else
                'Sales revisions match API row IDs within this annual resource. IDs may be reassigned when the publisher replaces a file; these are source-row differences, not verified transaction identities.'),
            'timing_note':'New to a retrieved snapshot does not mean sold today. Event dates, source modification dates and retrieval times remain separate. No prior reports are updated.'}


def save_changes(comparison, output_dir):
    """Keep a new versioned audit without replacing an earlier change report."""
    output_dir.mkdir(parents=True, exist_ok=True)
    name = f'changes_{comparison["dataset"]}_{datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")}.json'
    destination = output_dir / name
    if destination.exists():
        raise ValueError('Change-report destination already exists')
    with tempfile.TemporaryDirectory(prefix='.changes-', dir=output_dir) as directory:
        staged = Path(directory) / name
        staged.write_text(json.dumps(comparison, indent=2, sort_keys=True, allow_nan=False)+'\n', encoding='utf-8')
        staged.rename(destination)
    return destination


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('dataset', choices=SOURCES)
    parser.add_argument('--before', required=True, help='Earlier immutable snapshot ID')
    parser.add_argument('--after', required=True, help='Later immutable snapshot ID')
    parser.add_argument('--snapshot-dir', type=Path, default=DEFAULT_SNAPSHOTS)
    parser.add_argument('--output-dir', type=Path, default=PROJECT_ROOT/'reports/updates')
    args = parser.parse_args()
    try:
        comparison = compare_snapshots(args.dataset, args.before, args.after, args.snapshot_dir)
        path = save_changes(comparison, args.output_dir)
        print(f'Checked source-row changes: {comparison["counts"]}\nAudit: {path}\n{comparison["timing_note"]}')
    except (OSError, ValueError) as error:
        parser.exit(1, f'Could not compare snapshots: {error}\n')


if __name__ == '__main__':
    main()
