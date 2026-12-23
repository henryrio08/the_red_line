"""Export a checked property report as a focused offline summary and portable ZIP."""

import argparse
import hashlib
import json
import tempfile
import zipfile
from datetime import datetime, timezone
from pathlib import Path

from evidence_packet import load_notes, packet_data, read_report, require, select_comparisons
from hmda import PROJECT_ROOT, check_output_paths
from packet_view import PACKET_TEMPLATE, render_packet


DEFAULT_PACKETS = PROJECT_ROOT / 'reports/evidence_packets'


def build_packet(report_path, output_dir=DEFAULT_PACKETS, requested=None, notes_path=None, template_path=PACKET_TEMPLATE):
    """Publish a new complete directory only after its manifest and archive reconcile."""
    report, files = read_report(report_path)
    selected, omitted = select_comparisons(report, requested)
    created = datetime.now(timezone.utc)
    notes = None
    if notes_path is not None:
        notes, raw_notes = load_notes(notes_path, report['taxkey'], report['sales_period']['reporting_year'],
                                      {report['taxkey'], *[candidate['taxkey'] for candidate in selected]}, created.date())
        files['user_notes.json'] = raw_notes
    data = packet_data(report, selected, omitted, notes)
    template_bytes = template_path.read_bytes()
    source_names = {'json': report_path.name, 'html': report_path.with_suffix('.html').name}
    try:
        markup = render_packet(data, source_names, created.isoformat(), template_bytes.decode('utf-8'))
    except (KeyError, TypeError, AttributeError) as error:
        raise ValueError('Report is missing packet fields; rebuild the property report before export') from error
    files['packet.html'] = markup.encode('utf-8')
    instructions = (
        'THE RED LINE - EVIDENCE PACKET\n\n'
        'Extract the ZIP, then open packet.html. Browser Print / Save as PDF prints the summary.\n'
        'Keep all supporting files with the printed/exported summary. No automatic submission is performed.\n\n'
        f'Subject: {data["subject_taxkey"]}; selected sales year: {data["sales_year"]}.\n'
        f'Included comparison taxkeys: {", ".join(data["included_taxkeys"]) or "none"}.\n'
        f'Omitted displayed taxkeys: {", ".join(omitted) or "none"}.\n'
        f'The original {source_names["html"]} and {source_names["json"]} are copied byte for byte.\n'
        'The full candidate pool and row accounting remain in the original JSON.\n'
        + ('user_notes.json contains explicitly supplied, unverified observations/questions. References were not opened.\n' if notes is not None else 'No user notes were supplied.\n')
        + '\nmanifest.json lists byte lengths and SHA-256 file identities, excluding itself and the ZIP.\n'
        'These identify files; they do not authenticate publishers or verify supplied claims.\n'
        'The ZIP contains every packet file except the ZIP itself. The summary needs no internet to display; visiting source links does.\n\n'
        'Source credit: City of Milwaukee property/sales records, Creative Commons Attribution (version unspecified).\n'
        'Parcel geometry: Milwaukee DOA.ITMD.GIS.\n'
        'Historical spatial data: Robert K. Nelson, LaDale Winling, et al., Mapping Inequality, University of Richmond Digital Scholarship Lab, CC BY-NC 2.5.\n'
        'Preserve historical credit and noncommercial licensing: https://creativecommons.org/licenses/by-nc/2.5/\n'
        'The packet gives recorded evidence and open questions, not an estimated fair value or a finding of individual discrimination.\n'
    )
    files['README.txt'] = instructions.encode('utf-8')
    manifest = {
        'format_version': 1, 'generated_at_utc': created.isoformat(), 'subject_taxkey': data['subject_taxkey'], 'sales_year': data['sales_year'],
        'source_report': source_names, 'source_generated_at_utc': data['source_generated_at_utc'],
        'comparison_inputs': report['comparison_homes']['inputs'],
        'included_comparison_taxkeys': data['included_taxkeys'], 'omitted_displayed_taxkeys': omitted,
        'notes_status': data['notes_status'], 'template_sha256': hashlib.sha256(template_bytes).hexdigest(),
        'files': {name: {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()} for name, raw in files.items()},
        'manifest_note': 'Manifest and ZIP exclude their own checksums. File identities are not publisher authentication.',
    }
    files['manifest.json'] = (json.dumps(manifest, indent=2, sort_keys=True, allow_nan=False) + '\n').encode('utf-8')
    name = f'evidence_{data["subject_taxkey"]}_sales_{data["sales_year"]}_{created.strftime("%Y%m%dT%H%M%S%fZ")}'
    destination = output_dir / name
    require(not destination.exists(), 'Packet destination already exists; previous exports are preserved')
    inputs = [report_path, report_path.with_suffix('.html'), template_path] + ([notes_path] if notes_path else [])
    check_output_paths(inputs, [destination / filename for filename in [*files, 'packet.zip']])
    output_dir.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='.packet-', dir=output_dir) as directory:
        staged = Path(directory) / name
        staged.mkdir()
        for filename, raw in files.items():
            (staged / filename).write_bytes(raw)
        with zipfile.ZipFile(staged/'packet.zip', 'w', compression=zipfile.ZIP_DEFLATED) as archive:
            for filename in files:
                archive.write(staged/filename, arcname=filename)
        with zipfile.ZipFile(staged/'packet.zip') as archive:
            require(archive.testzip() is None and set(archive.namelist()) == set(files), 'Packet archive did not reconcile')
            for filename, raw in files.items():
                require(archive.read(filename) == raw, 'Packet archive changed an included file')
        for filename, identity in manifest['files'].items():
            raw = (staged/filename).read_bytes()
            require(len(raw) == identity['bytes'] and hashlib.sha256(raw).hexdigest() == identity['sha256'], 'Packet file does not match its manifest')
        staged.rename(destination)
    return destination/'packet.html', destination/'packet.zip'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--report', type=Path, required=True, help='Completed property report JSON; its matching HTML must be alongside it')
    parser.add_argument('--output-dir', type=Path, default=DEFAULT_PACKETS)
    parser.add_argument('--comparison-taxkey', action='append', help='Include a displayed parcel; repeat for an explicit subset, keeping physical rank')
    parser.add_argument('--notes', type=Path, help='Optional dated, referenced notes JSON following the example schema')
    args = parser.parse_args()
    try:
        summary, bundle = build_packet(args.report, args.output_dir, args.comparison_taxkey, args.notes)
        print(f'Printable evidence summary: {summary}\nPortable packet: {bundle}\nExtract the ZIP before opening its links.')
    except (OSError, ValueError, zipfile.BadZipFile) as error:
        parser.exit(1, f'Could not build evidence packet: {error}\n')


if __name__ == '__main__':
    main()
