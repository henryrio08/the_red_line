"""Reconcile version differences while preserving row identity and event-time limits."""

import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from download_properties import download, load_snapshot
from snapshot_changes import compare_snapshots, indexed_rows, save_changes
from test_property_download import FakeAPI, record
from test_sales_periods import SalesAPI, sales_row


class SnapshotChangeTests(unittest.TestCase):
    def test_parcel_changes_reconcile_and_ignore_api_row_renumbering(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            _, before = download('mprop', root, fetch=FakeAPI(), page_size=2)
            api = FakeAPI()
            api.rows = [record(10,'0012345678'),record(11,'0012345680'),record(12,'0012345681')]
            api.rows[0]['YR_ASSMT'] = '2026'
            _, after = download('mprop', root, True, api, page_size=2)
            result = compare_snapshots('mprop', before['snapshot_id'], after['snapshot_id'], root)
            self.assertEqual(result['counts'], {'added':1,'removed':1,'changed':1,'unchanged':1})
            self.assertEqual(result['changed'][0]['fields'], ['YR_ASSMT'])
            self.assertEqual(result['added'][0]['key'], '0012345681')
            self.assertEqual(result['removed'][0]['key'], '0012345679')
            counts = result['counts']
            self.assertEqual(counts['removed']+counts['changed']+counts['unchanged'], before['row_count'])
            self.assertEqual(counts['added']+counts['changed']+counts['unchanged'], after['row_count'])
            path = save_changes(result, root/'audits')
            self.assertEqual(json.loads(path.read_text()), result)
            self.assertNotEqual(save_changes(result, root/'audits'), path)

    def test_explicit_old_versions_do_not_move_the_latest_pointer(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            old, before = download('mprop', root, fetch=FakeAPI(), page_size=2)
            new, after = download('mprop', root, True, FakeAPI(), page_size=2)
            pointer = (root/'mprop/latest.json').read_bytes()
            self.assertEqual(load_snapshot('mprop', root, before['snapshot_id'])[0], old)
            result = compare_snapshots('mprop', before['snapshot_id'], after['snapshot_id'], root)
            self.assertEqual(result['counts'], {'added':0,'removed':0,'changed':0,'unchanged':3})
            self.assertEqual((root/'mprop/latest.json').read_bytes(), pointer)
            self.assertEqual(load_snapshot('mprop', root)[0], new)
            with self.assertRaises(ValueError): compare_snapshots('mprop', after['snapshot_id'], before['snapshot_id'], root)

    def test_corrupt_history_and_invalid_snapshot_paths_are_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            old, before = download('mprop', root, fetch=FakeAPI(), page_size=2)
            _, after = download('mprop', root, True, FakeAPI(), page_size=2)
            for version in ('../latest.json', 123, 'invented'):
                with self.assertRaises(ValueError): load_snapshot('mprop', root, version)
            old.write_bytes(old.read_bytes()+b'corruption')
            with self.assertRaises(ValueError): compare_snapshots('mprop', before['snapshot_id'], after['snapshot_id'], root)

    def test_sales_keep_repeated_parcels_and_label_source_row_differences(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory); api = SalesAPI()
            api.rows = [sales_row(row_id=1),sales_row(row_id=2,sold='02/01/2026')]
            _, before = download('sales_2026', root, fetch=api, page_size=2)
            api.rows[0]['Sale_price'] = '210000'
            api.rows.append(sales_row(row_id=3,sold='12/30/2026'))
            _, after = download('sales_2026', root, True, api, page_size=2)
            result = compare_snapshots('sales_2026', before['snapshot_id'], after['snapshot_id'], root)
            self.assertEqual(result['counts'], {'added':1,'removed':0,'changed':1,'unchanged':1})
            self.assertEqual(result['changed'][0]['fields'], ['Sale_price'])
            self.assertEqual(result['added'][0]['record']['Sale_date'], '12/30/2026')
            self.assertIn('not verified transaction identities', result['interpretation'])
            self.assertIn('does not mean sold today', result['timing_note'])

    def test_ambiguous_source_keys_are_not_silently_overwritten(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)/'rows.csv'
            for content in ('TAXKEY\n0012345678\n0012345678\n', 'TAXKEY\n123\n', '_id\nnot-an-id\n'):
                path.write_text(content)
                with self.assertRaises(ValueError): indexed_rows(path, content.splitlines()[0])


if __name__ == '__main__':
    unittest.main()
