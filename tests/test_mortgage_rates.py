"""Require dated explicit benchmark fields and preserve cached evidence on failure."""

import json
import sys
import tempfile
import unittest
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from mortgage_rates import download_pmms, load_pmms, parse_pmms


EXAMPLE = b'''<html><script>30-year Fixed-Rate Mortgage 99%</script><main>
<p>U.S. weekly mortgage rate averages as of 12/24/2026</p>
<p>30-year Fixed-Rate Mortgage</p><p>5.12%</p>
<p>15-year Fixed-Rate Mortgage</p><p>4.34%</p></main></html>'''


class MortgageRateTests(unittest.TestCase):
    def test_visible_dated_values_are_parsed_without_script_values(self):
        result = parse_pmms(EXAMPLE, date(2026,12,28))
        self.assertEqual(result, {'as_of_date':'2026-12-24','rates_percent':{'fixed_30_year':'5.12','fixed_15_year':'4.34'}})
        with self.assertRaises(ValueError): parse_pmms(EXAMPLE, date(2026,12,23))

    def test_changed_or_ambiguous_source_never_becomes_a_guessed_benchmark(self):
        for raw in (EXAMPLE.replace(b'12/24/2026',b'02/30/2026'),
                    EXAMPLE.replace(b'U.S. weekly mortgage rate averages',b'Other statistic'),
                    EXAMPLE.replace(b'5.12%',b'0%'),EXAMPLE.replace(b'4.34%',b'100%'),
                    EXAMPLE+b'<p>30-year Fixed-Rate Mortgage 5.12%</p>',EXAMPLE.replace(b'4.34%',b'not reported')):
            with self.assertRaises(ValueError): parse_pmms(raw, date(2026,12,28))

    def test_cache_identity_and_failed_refresh_preserve_the_previous_snapshot(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            first = download_pmms(root, fetch=lambda:EXAMPLE)
            pointer = (root/'latest.json').read_bytes()
            def unavailable(): raise AssertionError('Cache should not fetch')
            self.assertEqual(download_pmms(root, fetch=unavailable), first)
            with self.assertRaises(ValueError): download_pmms(root, True, lambda:b'<p>broken</p>')
            self.assertEqual((root/'latest.json').read_bytes(), pointer)
            self.assertEqual(load_pmms(root), first)
            second = download_pmms(root, True, lambda:EXAMPLE)
            self.assertNotEqual(second['snapshot_id'], first['snapshot_id'])
            self.assertTrue((root/first['snapshot_id']/'source.html').is_file())
            source = root/second['snapshot_id']/'source.html'; source.write_bytes(EXAMPLE+b'changed')
            with self.assertRaises(ValueError): load_pmms(root)

    def test_changed_metadata_or_snapshot_paths_are_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            saved = download_pmms(root, fetch=lambda:EXAMPLE)
            metadata = root/saved['snapshot_id']/'metadata.json'
            changed = json.loads(metadata.read_text()); changed['rates_percent']['fixed_30_year'] = '1.00'
            metadata.write_text(json.dumps(changed))
            with self.assertRaises(ValueError): load_pmms(root)
            (root/'latest.json').write_text(json.dumps({'snapshot_id':'../outside'}))
            with self.assertRaises(ValueError): load_pmms(root)


if __name__ == '__main__':
    unittest.main()
