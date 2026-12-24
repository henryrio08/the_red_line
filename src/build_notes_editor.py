"""Build a self-contained local notes editor from a checked property report."""

import argparse
import hashlib
import html
import json
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from string import Template

from evidence_packet import NOTES_SCHEMA, load_notes, read_report, require, select_comparisons
from hmda import PROJECT_ROOT, check_output_paths
from property_sources import site_address


DEFAULT_EDITORS = PROJECT_ROOT / 'reports/notes_editors'
EDITOR_TEMPLATE = PROJECT_ROOT / 'templates/notes_editor.html'
EDITOR_SCRIPT = PROJECT_ROOT / 'templates/notes_editor.js'


def editor_context(report, report_bytes, selected, initial_notes=None):
    """Expose only the allowed parcel choices and a context-scoped draft identity."""
    key, year = report['taxkey'], report['sales_period']['reporting_year']
    address = site_address(report['property']) or 'Address not recorded'
    parcels = [{'taxkey': key, 'label': f'Subject · {key} · {address}'}]
    for candidate in selected:
        parcels.append({'taxkey': candidate['taxkey'],
                        'label': f'Physical rank {candidate["rank"]} · {candidate["taxkey"]} · {site_address(candidate["property"]) or "Address not recorded"}'})
    identity = json.dumps({'report_json_sha256': hashlib.sha256(report_bytes).hexdigest(),
                           'included_parcels': [parcel['taxkey'] for parcel in parcels]}, sort_keys=True)
    context_id = hashlib.sha256(identity.encode('utf-8')).hexdigest()
    return {
        'subject_taxkey': key, 'sales_year': year, 'parcels': parcels, 'schema': NOTES_SCHEMA,
        'context_id': context_id, 'storage_key': 'red_line_notes_v1:' + context_id,
        'download_filename': f'notes_{key}_sales_{year}.json',
        'initial_notes': initial_notes if initial_notes is not None else {
            'format_version': NOTES_SCHEMA['format_version'], 'subject_taxkey': key, 'sales_year': year,
            'purpose': 'Questions for a property record review', 'observations': [], 'questions': [],
        },
    }


def build_editor(report_path, output_dir=DEFAULT_EDITORS, requested=None, notes_path=None,
                 template_path=EDITOR_TEMPLATE, script_path=EDITOR_SCRIPT):
    """Freeze exact reference files and publish a complete editor directory atomically."""
    report, files = read_report(report_path)
    selected, _ = select_comparisons(report, requested)
    initial_notes = None
    if notes_path is not None:
        initial_notes, raw = load_notes(notes_path, report['taxkey'], report['sales_period']['reporting_year'],
                                        {report['taxkey'], *[candidate['taxkey'] for candidate in selected]})
        files['initial_notes.json'] = raw
    context = editor_context(report, files[report_path.name], selected, initial_notes)
    embedded = json.dumps(context, ensure_ascii=True, allow_nan=False).replace('<', '\\u003c').replace('>', '\\u003e').replace('&', '\\u0026')
    script = script_path.read_text(encoding='utf-8')
    require('</script' not in script.lower(), 'Editor script contains an unsafe closing script tag')
    created = datetime.now(timezone.utc)
    values = {
        'address': site_address(report['property']) or 'Site address not recorded', 'taxkey': report['taxkey'],
        'sales_year': str(context['sales_year']), 'comparison_count': str(len(selected)),
        'source_generated': report['generated_at_utc'], 'generated': created.isoformat(),
        'source_html': report_path.with_suffix('.html').name, 'source_json': report_path.name,
    }
    markup = Template(template_path.read_text(encoding='utf-8')).substitute(
        **{key: html.escape(value, quote=True) for key, value in values.items()}, context=embedded, script=script)
    files['notes_editor.html'] = markup.encode('utf-8')
    name = f'notes_{context["subject_taxkey"]}_sales_{context["sales_year"]}_{created.strftime("%Y%m%dT%H%M%S%fZ")}'
    destination = output_dir / name
    require(not destination.exists(), 'Editor destination exists; earlier editors are preserved')
    check_output_paths([report_path, report_path.with_suffix('.html'), template_path, script_path] + ([notes_path] if notes_path else []),
                       [destination / filename for filename in files])
    output_dir.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='.notes-editor-', dir=output_dir) as directory:
        staged = Path(directory) / name; staged.mkdir()
        for filename, raw in files.items():
            (staged / filename).write_bytes(raw)
        require(all((staged / filename).read_bytes() == raw for filename, raw in files.items()), 'Editor reference files did not reconcile')
        staged.rename(destination)
    return destination / 'notes_editor.html'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--report', type=Path, required=True, help='Completed report JSON with its matching HTML alongside it')
    parser.add_argument('--output-dir', type=Path, default=DEFAULT_EDITORS)
    parser.add_argument('--comparison-taxkey', action='append', help='Limit notes to a displayed comparison subset; repeat for each parcel')
    parser.add_argument('--notes', type=Path, help='Optional valid notes JSON to preload')
    args = parser.parse_args()
    try:
        editor = build_editor(args.report, args.output_dir, args.comparison_taxkey, args.notes)
        print(f'Local notes editor: {editor}\nOpen the HTML, then download notes JSON for your evidence packet.')
    except (OSError, ValueError) as error:
        parser.exit(1, f'Could not build notes editor: {error}\n')


if __name__ == '__main__':
    main()
