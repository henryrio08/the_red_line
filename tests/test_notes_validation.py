"""Keep the authoritative notes contract and pure browser checks aligned."""

import copy
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from datetime import date, datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))

from evidence_packet import NOTES_SCHEMA, validate_notes
from test_evidence_packet import SUBJECT, OTHER, fixture_report, notes_example


class NotesValidationTests(unittest.TestCase):
    def test_shared_validator_returns_original_without_mutation(self):
        notes = notes_example(); before = copy.deepcopy(notes)
        self.assertIs(validate_notes(notes, SUBJECT, 2026, {SUBJECT, OTHER}, date(2026, 12, 23)), notes)
        self.assertEqual(notes, before)

    def test_version_and_year_booleans_are_not_integer_versions(self):
        for field in ('format_version', 'sales_year'):
            notes = notes_example(); notes[field] = True
            with self.assertRaises(ValueError): validate_notes(notes, SUBJECT, 2026, {SUBJECT, OTHER})

    def test_validation_cutoff_is_a_calendar_date(self):
        with self.assertRaises(ValueError):
            validate_notes(notes_example(), SUBJECT, 2026, {SUBJECT, OTHER}, datetime(2026, 12, 23))

    @unittest.skipUnless(shutil.which('node'), 'Node is optional for pure browser-validation parity checks')
    def test_browser_validator_agrees_with_python_for_notes_corpus(self):
        cases = [notes_example(), None, [], {}, {**notes_example(), 'extra': 'unexpected'}]
        changes = [lambda n: n.update(format_version=True), lambda n: n.update(sales_year=True),
                   lambda n: n.update(subject_taxkey=OTHER), lambda n: n.update(purpose='😀'*1000),
                   lambda n: n.update(purpose='😀'*1001), lambda n: n.update(purpose='\x1c'),
                   lambda n: n.update(purpose='\ufeff'), lambda n: n.update(purpose='\u0085'),
                   lambda n: n.update(questions=['q']*25), lambda n: n.update(questions=['q']*26),
                   lambda n: n.update(questions=['q'*1000]), lambda n: n.update(questions=['q'*1001]),
                   lambda n: n.update(observations=n['observations']*50), lambda n: n.update(observations=n['observations']*51),
                   lambda n: n['observations'][0].update(taxkey='9999999999'),
                   lambda n: n['observations'][0].update(observed_on='2026-12-24'),
                   lambda n: n['observations'][0].update(observed_on='2025-02-29'),
                   lambda n: n['observations'][0].update(observed_on='2024-02-29'),
                   lambda n: n['observations'][0].update(observed_on='0001-01-01'),
                   lambda n: n['observations'][0].update(observed_on='20261201'),
                   lambda n: n['observations'][0].update(observed_on=None),
                   lambda n: n['observations'][0].update(time_context=[]),
                   lambda n: n['observations'][0].update(reference=''),
                   lambda n: n['observations'][0].update(statement='😀'*4000),
                   lambda n: n['observations'][0].update(statement='😀'*4001)]
        for change in changes:
            notes = notes_example(); change(notes); cases.append(notes)
        accepted = []
        for notes in cases:
            try:
                validate_notes(notes, SUBJECT, 2026, {SUBJECT, OTHER}, date(2026, 12, 23))
                accepted.append(True)
            except ValueError:
                accepted.append(False)
        context = {'schema': NOTES_SCHEMA, 'subject_taxkey': SUBJECT, 'sales_year': 2026,
                   'parcels': [{'taxkey': SUBJECT}, {'taxkey': OTHER}]}
        run = subprocess.run([shutil.which('node'), str(Path(__file__).with_name('check_notes_editor.cjs'))],
                             input=json.dumps({'context': context, 'today': '2026-12-23', 'cases': cases}),
                             text=True, capture_output=True, check=True)
        self.assertEqual(json.loads(run.stdout), accepted)
        self.assertEqual(len(cases), 30)

    @unittest.skipUnless(shutil.which('node'), 'Node is optional for pure browser-draft checks')
    def test_drafts_keep_unfinished_work_but_reject_another_context(self):
        partial = notes_example(); partial['purpose'] = ''; partial['observations'][0].update(observed_on='', time_context='', reference='', statement='')
        future = notes_example(); future['observations'][0]['observed_on'] = '2099-01-01'
        long = notes_example(); long['observations'][0]['statement'] = 'x'*4001
        wrong = notes_example(); wrong['subject_taxkey'] = OTHER
        unknown = notes_example(); unknown['observations'][0]['taxkey'] = '9999999999'
        invalid_date = notes_example(); invalid_date['observations'][0]['observed_on'] = '2025-02-30'
        huge = notes_example(); huge['purpose'] = 'x'*(2*1024*1024)
        cases = [partial, future, long, wrong, unknown, invalid_date, huge]
        context = {'schema': NOTES_SCHEMA, 'subject_taxkey': SUBJECT, 'sales_year': 2026,
                   'parcels': [{'taxkey': SUBJECT}, {'taxkey': OTHER}]}
        run = subprocess.run([shutil.which('node'), str(Path(__file__).with_name('check_notes_editor.cjs'))],
                             input=json.dumps({'context': context, 'today': '2026-12-23', 'cases': cases, 'mode': 'draft'}),
                             text=True, capture_output=True, check=True)
        self.assertEqual(json.loads(run.stdout), [True, True, True, False, False, False, False])
        for notes in cases[:3]:
            with self.assertRaises(ValueError): validate_notes(notes, SUBJECT, 2026, {SUBJECT, OTHER}, date(2026, 12, 23))

    @unittest.skipUnless(shutil.which('node'), 'Node is optional for isolated controller checks')
    def test_controller_preserves_edits_and_download_matches_packet_schema(self):
        context = {'schema': NOTES_SCHEMA, 'subject_taxkey': SUBJECT, 'sales_year': 2026,
                   'parcels': [{'taxkey': SUBJECT}, {'taxkey': OTHER}], 'storage_key': 'isolated-unit-test',
                   'context_id': 'isolated-unit-test', 'download_filename': f'notes_{SUBJECT}_sales_2026.json'}
        run = subprocess.run([shutil.which('node'), str(Path(__file__).with_name('check_notes_controller.cjs'))],
                             input=json.dumps({'context': context, 'notes': notes_example()}),
                             text=True, capture_output=True, check=True)
        result = json.loads(run.stdout)
        self.assertEqual(result['checks'], 'passed')
        validate_notes(result['download'], SUBJECT, 2026, {SUBJECT, OTHER})
        self.assertEqual(result['download'], notes_example())
        from build_evidence_packet import build_packet
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory); report = fixture_report(root)
            notes = root/'downloaded-notes.json'; notes.write_text(json.dumps(result['download']))
            summary, _ = build_packet(report, root/'packets', notes_path=notes)
            self.assertEqual(json.loads((summary.parent/'user_notes.json').read_text()), result['download'])
            self.assertIn('User-supplied observations — unverified', summary.read_text())

    @unittest.skipUnless(shutil.which('node'), 'Node is optional for isolated transfer regression checks')
    def test_import_and_download_edge_cases(self):
        context = {'schema': NOTES_SCHEMA, 'subject_taxkey': SUBJECT, 'sales_year': 2026,
                   'parcels': [{'taxkey': SUBJECT}, {'taxkey': OTHER}], 'storage_key': 'isolated-transfer-test',
                   'context_id': 'isolated-transfer-test', 'download_filename': f'notes_{SUBJECT}_sales_2026.json'}
        for scenario in ('pasted_json', 'utf8_file', 'invalid_utf8_file', 'read_errors', 'size_boundary', 'stale_import', 'restore_cancels',
                         'edits_kept_during_read', 'download_preserves', 'download_failures'):
            with self.subTest(scenario=scenario):
                run = subprocess.run([shutil.which('node'), str(Path(__file__).with_name('check_notes_transfers.cjs'))],
                                     input=json.dumps({'context': context, 'notes': notes_example(), 'scenario': scenario}),
                                     text=True, capture_output=True)
                self.assertEqual(run.returncode, 0, run.stderr)
                self.assertEqual(json.loads(run.stdout)['result'], 'passed')

    @unittest.skipUnless(shutil.which('node'), 'Node is optional for rendered editor checks')
    def test_rendered_editor_preserves_text_counters_guidance_and_focus(self):
        context = {'schema': NOTES_SCHEMA, 'subject_taxkey': SUBJECT, 'sales_year': 2026,
                   'parcels': [{'taxkey': SUBJECT, 'label': 'Invented subject'},
                               {'taxkey': OTHER, 'label': 'Invented comparison'}],
                   'storage_key': 'isolated-layout-test', 'context_id': 'isolated-layout-test',
                   'download_filename': f'notes_{SUBJECT}_sales_2026.json'}
        run = subprocess.run([shutil.which('node'), str(Path(__file__).with_name('check_notes_layout.cjs'))],
                             input=json.dumps({'context': context, 'notes': notes_example()}),
                             text=True, capture_output=True)
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertEqual(json.loads(run.stdout)['checks'], 'passed')


if __name__ == '__main__':
    unittest.main()
