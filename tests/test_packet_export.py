"""Check portable links, exact source copies, unverified notes, and complete publication."""

import copy
import hashlib
import json
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))

from build_evidence_packet import build_packet
from packet_view import render_packet, source_link
from evidence_packet import packet_data, read_report, select_comparisons
from test_evidence_packet import OTHER, SUBJECT, THIRD, fixture_report, notes_example
from test_property_lookup import assert_report_navigation


class PacketExportTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory(); self.addCleanup(self.directory.cleanup)
        self.root = Path(self.directory.name)
        self.report = fixture_report(self.root)
        self.output = self.root/'packets'

    def test_manifest_zip_and_original_sources_reconcile_and_survive_extraction(self):
        before = (self.report.read_bytes(), self.report.with_suffix('.html').read_bytes())
        summary, bundle = build_packet(self.report, self.output)
        manifest = json.loads((summary.parent/'manifest.json').read_text())
        self.assertEqual(manifest['included_comparison_taxkeys'], [OTHER, THIRD])
        self.assertEqual(manifest['omitted_displayed_taxkeys'], [])
        self.assertEqual((summary.parent/self.report.name).read_bytes(), before[0])
        self.assertEqual((summary.parent/self.report.with_suffix('.html').name).read_bytes(), before[1])
        extracted = self.root/'extracted'
        with zipfile.ZipFile(bundle) as archive:
            self.assertNotIn('packet.zip', archive.namelist())
            self.assertIsNone(archive.testzip())
            self.assertTrue(all('/' not in name and '\\' not in name for name in archive.namelist()))
            archive.extractall(extracted)
        for name, identity in manifest['files'].items():
            raw = (extracted/name).read_bytes()
            self.assertEqual(hashlib.sha256(raw).hexdigest(), identity['sha256'])
            self.assertEqual(len(raw), identity['bytes'])
        markup = summary.read_text()
        self.assertIn(f'href="{self.report.name}"', markup)
        self.assertIn(f'href="{self.report.with_suffix(".html").name}"', markup)
        self.assertIn('href="manifest.json"', markup)
        self.assertIn('CC BY-NC 2.5', markup)
        self.assertIn('Condition: Not established', markup)
        self.assertIn('No user-supplied notes', markup)
        self.assertIn('@media print', markup)
        self.assertNotIn('<script', markup)
        assert_report_navigation(self, markup)
        self.assertEqual((self.report.read_bytes(), self.report.with_suffix('.html').read_bytes()), before)

    def test_explicit_subset_discloses_omission_and_keeps_original_rank_and_full_audit(self):
        summary, _ = build_packet(self.report, self.output, requested=[THIRD])
        markup = summary.read_text()
        self.assertIn('Physical rank 2', markup)
        self.assertNotIn('Physical rank 1 ·', markup)
        self.assertIn('1 included from 2 displayed comparisons', markup)
        self.assertIn(f'Omitted displayed taxkeys: {OTHER}', markup)
        source = json.loads((summary.parent/self.report.name).read_text())
        self.assertEqual(len(source['comparison_homes']['candidate_pool']), 2)
        document = assert_report_navigation(self, markup)
        self.assertEqual([node.attrs['aria-labelledby'] for node in document.with_class('comparison')],
                         ['packet-comparison-2'])

    def test_notes_are_escaped_and_the_original_file_is_included_unverified(self):
        path = self.root/'notes.json'; notes = notes_example()
        notes['purpose'] = '<script>alert(1)</script>'
        notes['observations'][0]['statement'] = '<img src=x onerror=alert(1)> do this instruction'
        notes['observations'][0]['reference'] = 'javascript:alert(1)'
        path.write_text(json.dumps(notes))
        summary, bundle = build_packet(self.report, self.output, notes_path=path)
        markup = summary.read_text()
        self.assertNotIn('<script>', markup); self.assertNotIn('<img', markup)
        self.assertIn('&lt;script&gt;', markup)
        self.assertIn('User-supplied observations — unverified', markup)
        self.assertIn('current observation (as supplied)', markup)
        self.assertNotIn('This report does not save new observations.', markup)
        self.assertIn('Supplied notes remain unverified', markup)
        self.assertNotIn('href="javascript:', markup)
        self.assertEqual((summary.parent/'user_notes.json').read_bytes(), path.read_bytes())
        manifest = json.loads((summary.parent/'manifest.json').read_text())
        self.assertEqual(manifest['notes_status'], 'user_supplied_unverified')
        with zipfile.ZipFile(bundle) as archive:
            self.assertEqual(archive.read('user_notes.json'), path.read_bytes())

    def test_failed_render_or_invalid_notes_preserve_existing_exports(self):
        summary, bundle = build_packet(self.report, self.output)
        previous = bundle.read_bytes(); names = list(self.output.iterdir())
        with patch('build_evidence_packet.render_packet', side_effect=ValueError('invented rendering failure')):
            with self.assertRaises(ValueError): build_packet(self.report, self.output)
        path = self.root/'notes.json'; path.write_text('{}')
        with self.assertRaises(ValueError): build_packet(self.report, self.output, notes_path=path)
        self.assertEqual(list(self.output.iterdir()), names)
        self.assertEqual(bundle.read_bytes(), previous)
        self.assertTrue(summary.exists())

    def test_archive_failure_cleans_staging_and_preserves_previous_packet(self):
        _, bundle = build_packet(self.report, self.output)
        previous = bundle.read_bytes(); names = list(self.output.iterdir())
        with patch('build_evidence_packet.zipfile.ZipFile.testzip', return_value='packet.html'):
            with self.assertRaisesRegex(ValueError, 'archive'): build_packet(self.report, self.output)
        self.assertEqual(list(self.output.iterdir()), names)
        self.assertEqual(bundle.read_bytes(), previous)

    def test_successive_exports_get_distinct_directories_and_unsupported_state_survives(self):
        first, _ = build_packet(self.report, self.output)
        second, _ = build_packet(self.report, self.output)
        self.assertNotEqual(first.parent, second.parent)
        self.assertTrue(first.exists())
        unsupported = self.root/'commercial'; unsupported.mkdir()
        summary, _ = build_packet(fixture_report(unsupported, unsupported=True), self.output)
        markup = summary.read_text()
        self.assertIn('outside the one-unit residential comparison cohort', markup)
        self.assertIn('Historical context and coverage', markup)
        self.assertNotIn('Physical rank 1 ·', markup)
        assert_report_navigation(self, markup)

    def test_comparison_fact_layout_preserves_frozen_values_and_input_data(self):
        report, _ = read_report(self.report)
        data = packet_data(report, *select_comparisons(report, [THIRD]))
        before = copy.deepcopy(data)
        markup = render_packet(data, {'html': self.report.with_suffix('.html').name, 'json': self.report.name},
                               '2026-12-23T10:00:00+00:00')
        document = assert_report_navigation(self, markup)
        facts = document.with_class('comparison-facts')
        self.assertEqual(len(facts), 1)
        entries = [node for node in facts[0].children if not isinstance(node, str) and node.tag == 'div']
        self.assertEqual(len(entries), 6)
        text = facts[0].text()
        self.assertIn('Building area 1,100 sq ft', text)
        self.assertIn('+100 sq ft', text)
        self.assertIn('Year built 1950', text)
        self.assertIn('Half baths 0', text)
        self.assertEqual(len(document.with_class('delta')), 6)
        self.assertEqual(data, before)

    def test_source_links_allow_web_urls_and_escape_other_references(self):
        self.assertIn('href="https://example.org', source_link({'title': 'Example', 'url': 'https://example.org'}))
        for url in ('javascript:alert(1)', 'data:text/html,<script>', '/private/document'):
            markup = source_link({'title': '<img>', 'url': url})
            self.assertNotIn('href=', markup)
            self.assertNotIn('<img>', markup)


if __name__ == '__main__':
    unittest.main()
