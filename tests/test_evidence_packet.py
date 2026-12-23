"""Validate frozen evidence, explicit selection, and bounded unverified notes."""

import copy
import json
import sys
import tempfile
import unittest
from datetime import date
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))

from evidence_packet import load_notes, packet_data, read_report, select_comparisons, validate_report
from hmda import file_sha256
from property_lookup import build_report
from property_sources import PROPERTY_FIELDS, SOURCES
from sales_periods import sales_definition
from test_comparison_homes import home, sale
from test_property_lookup import write_csv


SUBJECT = '0012345678'
OTHER = '0012345679'
THIRD = '0012345680'


def fixture_report(root, year=2026, unsupported=False):
    properties, sales = root/'properties.csv', root/'sales.csv'
    write_csv(properties, PROPERTY_FIELDS, [home(C_A_CLASS='2' if unsupported else '1'), home(OTHER), home(THIRD, BLDG_AREA='1100')])
    rows = [sale(OTHER, '1', Sale_date=f'01/02/{year}'), sale(THIRD, '2', Sale_date=f'02/03/{year}')]
    if year != 2024:
        for row in rows:
            row['SoldasVacantFlag'] = '0'; row.pop('SoldAsVacantLand')
    write_csv(sales, sales_definition(year)['fields'], rows)
    def snapshot(name, unused):
        path = properties if name == 'mprop' else sales
        return path, {'dataset': name, 'resource_id': SOURCES[name]['resource_id'], 'snapshot_id': 'invented-'+name, 'resource_last_modified': '2026-12-01',
                      'retrieved_at_utc': '2026-12-23T10:00:00+00:00', 'csv_sha256': file_sha256(path),
                      'row_count': 3 if name == 'mprop' else 2, 'catalog_url': 'https://data.milwaukee.gov/dataset/mprop'}
    with patch('property_lookup.load_snapshot', side_effect=snapshot):
        return build_report(SUBJECT, root, root/'reports', root/'history', sales_year=year)[1]


def notes_example(year=2026):
    return {'format_version': 1, 'subject_taxkey': SUBJECT, 'sales_year': year,
            'purpose': 'Questions for a record review', 'questions': ['Which source explains the different bath count?'],
            'observations': [{'taxkey': OTHER, 'observed_on': '2026-12-01', 'time_context': 'current',
                              'reference': 'Invented inspection document, page 2', 'statement': 'Synthetic note for testing only.'}]}


class EvidencePacketTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory(); self.addCleanup(self.directory.cleanup)
        self.root = Path(self.directory.name)
        self.path = fixture_report(self.root)
        self.report, self.files = read_report(self.path)

    def test_reads_matching_pair_and_preserves_exact_original_bytes(self):
        self.assertEqual(self.files[self.path.name], self.path.read_bytes())
        self.assertEqual(self.files[self.path.with_suffix('.html').name], self.path.with_suffix('.html').read_bytes())
        self.assertEqual(validate_report(self.report), (SUBJECT, 2026))

    def test_changed_html_and_old_or_inconsistent_audits_are_rejected(self):
        self.path.with_suffix('.html').write_text('changed')
        with self.assertRaisesRegex(ValueError, 'HTML'): read_report(self.path)
        changes = [lambda d: d.update(format_version=1), lambda d: d.update(taxkey=OTHER),
                   lambda d: d['sales_period'].update(reporting_year=2025),
                   lambda d: d['comparison_review']['inputs'].update(sales_csv_sha256='0'*64),
                   lambda d: d['comparison_homes']['row_outcomes'].update(eligible=99),
                   lambda d: d['comparison_review']['candidates'].reverse(),
                   lambda d: d['comparison_review']['candidates'][0].update(distance_m=0, distance_miles=0),
                   lambda d: d['comparison_review']['candidates'][0].update(condition_status='good'),
                   lambda d: (d['sources']['mprop'].update(resource_id='wrong'), d['comparison_review']['record_sources']['mprop'].update(resource_id='wrong')),
                   lambda d: d['neighborhood_history'].update(taxkey=OTHER)]
        for change in changes:
            changed = copy.deepcopy(self.report); change(changed)
            with self.subTest(change=change), self.assertRaises(ValueError): validate_report(changed)
        for malformed in (None, [], {}, {'format_version': 2}):
            with self.assertRaises(ValueError): validate_report(malformed)

    def test_subset_retains_physical_order_and_records_omissions(self):
        selected, omitted = select_comparisons(self.report, [THIRD, OTHER])
        self.assertEqual([item['taxkey'] for item in selected], [OTHER, THIRD])
        self.assertEqual(omitted, [])
        selected, omitted = select_comparisons(self.report, [THIRD])
        self.assertEqual([item['rank'] for item in selected], [2])
        self.assertEqual(omitted, [OTHER])
        for invalid in ([], [OTHER, OTHER], [SUBJECT], ['9999999999']):
            with self.assertRaises(ValueError): select_comparisons(self.report, invalid)

    def test_packet_organizes_notes_without_mutating_or_reranking_source(self):
        before = copy.deepcopy(self.report)
        selected, omitted = select_comparisons(self.report, [THIRD])
        result = packet_data(self.report, selected, omitted)
        self.assertEqual(result['notes_status'], 'not_supplied')
        self.assertEqual(result['comparisons'][0]['candidate']['rank'], 2)
        result['property']['YR_ASSMT'] = 'changed'
        self.assertEqual(self.report, before)

    def test_notes_keep_dates_references_and_unverified_status(self):
        path = self.root/'notes.json'; path.write_text(json.dumps(notes_example()))
        notes, raw = load_notes(path, SUBJECT, 2026, {SUBJECT, OTHER}, date(2026, 12, 23))
        result = packet_data(self.report, *select_comparisons(self.report), notes)
        self.assertEqual(raw, path.read_bytes())
        self.assertEqual(result['notes_status'], 'user_supplied_unverified')
        self.assertEqual(result['notes']['observations'][0]['time_context'], 'current')
        self.assertEqual(result['notes']['observations'][0]['reference'], notes_example()['observations'][0]['reference'])

    def test_notes_reject_wrong_context_future_dates_and_unreferenced_claims(self):
        path = self.root/'notes.json'
        changes = [lambda d: d.update(subject_taxkey=OTHER), lambda d: d.update(sales_year=2025),
                   lambda d: d['observations'][0].update(taxkey=THIRD),
                   lambda d: d['observations'][0].update(observed_on='2026-12-24'),
                   lambda d: d['observations'][0].update(observed_on='2026-02-30'),
                   lambda d: d['observations'][0].update(observed_on='20261201'),
                   lambda d: d['observations'][0].update(reference=''),
                   lambda d: d['observations'][0].update(time_context='verified'),
                   lambda d: d['observations'][0].update(time_context=[]),
                   lambda d: d.update(questions=['']), lambda d: d.update(extra='unexpected')]
        for change in changes:
            data = notes_example(); change(data); path.write_text(json.dumps(data))
            with self.subTest(change=change), self.assertRaises(ValueError):
                load_notes(path, SUBJECT, 2026, {SUBJECT, OTHER}, date(2026, 12, 23))

    def test_unsupported_subject_keeps_facts_and_history_without_invented_comparisons(self):
        other_root = self.root/'unsupported'; other_root.mkdir()
        report, _ = read_report(fixture_report(other_root, unsupported=True))
        selected, omitted = select_comparisons(report)
        result = packet_data(report, selected, omitted)
        self.assertEqual(result['comparison_status'], 'subject_unsupported')
        self.assertEqual(result['comparisons'], [])
        self.assertTrue(result['history']['cards'])

    def test_legacy_2024_filename_is_retained(self):
        other_root = self.root/'baseline'; other_root.mkdir()
        path = fixture_report(other_root, year=2024)
        report, files = read_report(path)
        self.assertEqual(path.name, f'property_{SUBJECT}.json')
        self.assertEqual(report['sales_period']['reporting_year'], 2024)
        self.assertIn(f'property_{SUBJECT}.html', files)


if __name__ == '__main__':
    unittest.main()
