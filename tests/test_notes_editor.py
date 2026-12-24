"""Protect frozen editor context, safe embedded data, and prior files on failure."""

import json
import re
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))

from build_notes_editor import build_editor, editor_context
from evidence_packet import read_report, select_comparisons, validate_notes
from test_evidence_packet import OTHER, SUBJECT, THIRD, fixture_report, notes_example


def embedded_context(path):
    markup = path.read_text()
    match = re.search(r'<script type="application/json" id="notes-context">(.*?)</script>', markup, re.S)
    return json.loads(match.group(1))


class NotesEditorTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory(); self.addCleanup(self.directory.cleanup)
        self.root = Path(self.directory.name)
        self.report = fixture_report(self.root)
        self.output = self.root/'editors'

    def test_default_editor_uses_real_subject_and_displayed_parcels_with_exact_source_copies(self):
        before = (self.report.read_bytes(), self.report.with_suffix('.html').read_bytes())
        editor = build_editor(self.report, self.output)
        context = embedded_context(editor)
        self.assertEqual(context['subject_taxkey'], SUBJECT)
        self.assertEqual(context['sales_year'], 2026)
        self.assertEqual([parcel['taxkey'] for parcel in context['parcels']], [SUBJECT, OTHER, THIRD])
        validate_notes(context['initial_notes'], SUBJECT, 2026, {SUBJECT, OTHER, THIRD})
        self.assertEqual(context['download_filename'], f'notes_{SUBJECT}_sales_2026.json')
        self.assertEqual((editor.parent/self.report.name).read_bytes(), before[0])
        self.assertEqual((editor.parent/self.report.with_suffix('.html').name).read_bytes(), before[1])
        markup = editor.read_text()
        self.assertIn('No notes are sent to a server', markup)
        self.assertIn('Download notes JSON', markup)
        self.assertNotIn('<script src=', markup)
        self.assertEqual((self.report.read_bytes(), self.report.with_suffix('.html').read_bytes()), before)

    def test_subset_retains_original_ranks_and_changes_draft_context(self):
        full = embedded_context(build_editor(self.report, self.output))
        subset = embedded_context(build_editor(self.report, self.output, requested=[THIRD]))
        self.assertEqual([parcel['taxkey'] for parcel in subset['parcels']], [SUBJECT, THIRD])
        self.assertIn('Physical rank 2', subset['parcels'][1]['label'])
        self.assertNotEqual(full['storage_key'], subset['storage_key'])
        self.assertNotEqual(full['context_id'], subset['context_id'])

    def test_editor_versions_share_context_only_for_identical_frozen_input_and_selection(self):
        first = build_editor(self.report, self.output)
        second = build_editor(self.report, self.output)
        self.assertNotEqual(first.parent, second.parent)
        self.assertEqual(embedded_context(first)['storage_key'], embedded_context(second)['storage_key'])
        report, files = read_report(self.report); selected, _ = select_comparisons(report)
        old = editor_context(report, files[self.report.name], selected)
        changed = editor_context(report, files[self.report.name] + b' ', selected)
        self.assertNotEqual(old['storage_key'], changed['storage_key'])

    def test_supplied_text_is_safely_embedded_and_roundtrips_exactly(self):
        notes = notes_example(); notes['purpose'] = '</script><script>alert(1)</script> & 😀'
        notes['observations'][0]['reference'] = '</ScRiPt><img src=x onerror=alert(1)>'
        path = self.root/'notes.json'; path.write_text(json.dumps(notes))
        editor = build_editor(self.report, self.output, notes_path=path)
        self.assertEqual(embedded_context(editor)['initial_notes'], notes)
        self.assertEqual((editor.parent/'initial_notes.json').read_bytes(), path.read_bytes())
        self.assertEqual(editor.read_text().lower().count('</script>'), 2)
        self.assertNotIn('<img src=x', editor.read_text())

    def test_invalid_preload_or_script_preserves_existing_editor(self):
        editor = build_editor(self.report, self.output); before = editor.read_bytes()
        names = list(self.output.iterdir())
        path = self.root/'notes.json'; path.write_text(json.dumps(notes_example()))
        with self.assertRaises(ValueError): build_editor(self.report, self.output, requested=[THIRD], notes_path=path)
        script = self.root/'bad.js'; script.write_text('console.log("</script>")')
        with self.assertRaises(ValueError): build_editor(self.report, self.output, script_path=script)
        self.assertEqual(list(self.output.iterdir()), names)
        self.assertEqual(editor.read_bytes(), before)

    def test_staging_failure_does_not_publish_partial_editor(self):
        editor = build_editor(self.report, self.output); names = list(self.output.iterdir())
        with patch('build_notes_editor.Path.write_bytes', side_effect=OSError('invented disk failure')):
            with self.assertRaises(OSError): build_editor(self.report, self.output)
        self.assertEqual(list(self.output.iterdir()), names)
        self.assertTrue(editor.exists())

    def test_commercial_subject_only_offers_subject_notes(self):
        root = self.root/'unsupported'; root.mkdir()
        editor = build_editor(fixture_report(root, unsupported=True), self.output)
        self.assertEqual([parcel['taxkey'] for parcel in embedded_context(editor)['parcels']], [SUBJECT])


if __name__ == '__main__':
    unittest.main()
