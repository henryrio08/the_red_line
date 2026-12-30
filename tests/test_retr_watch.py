"""Exercise automatic local intake with isolated files; never contact the state or wait on real clocks."""

import json
import sys
import tempfile
import unittest
from datetime import timedelta
from pathlib import Path
from threading import Lock
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from import_retr import import_export
from retr_history import load_history,history_records
from watch_retr import StatePriceWorker,fingerprint,stable_bytes
from test_retr_import import raw,xml_report,child
from test_retr_history import NOW


class RETRWatchTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.base=Path(self.temp.name);self.inbox=self.base/'inbox';self.inbox.mkdir()
        self.root=self.base/'selected';self.worker=StatePriceWorker(self.root,self.inbox,Lock(),5)

    def write(self,name='202612RETRReport.xml',documents=('00012345',)):
        path=self.inbox/name;path.write_bytes(raw(xml_report(documents)));return path

    def test_completed_downloads_are_automatic_after_two_stable_checks_and_restart_is_idempotent(self):
        path=self.write()
        first=self.worker.run_once(NOW)
        self.assertEqual(first['pending_files'],1)
        self.assertFalse((self.root/'automatic/latest.json').exists())
        second=self.worker.run_once(NOW+timedelta(seconds=5))
        self.assertEqual((second['state'],second['return_group_count']),('checked',1))
        self.assertTrue(second['published_history'])
        pointer=(self.root/'automatic/latest.json').read_bytes()
        with patch('watch_retr.stable_bytes',side_effect=AssertionError('unchanged file was reread')):
            self.worker.run_once(NOW+timedelta(seconds=10))
        self.assertEqual((self.root/'automatic/latest.json').read_bytes(),pointer)
        restarted=StatePriceWorker(self.root,self.inbox,Lock(),5)
        restarted.run_once(NOW+timedelta(seconds=15));result=restarted.run_once(NOW+timedelta(seconds=20))
        self.assertFalse(result['published_history'])
        self.assertEqual(result['source_count'],1)
        self.assertEqual(path.read_bytes(),raw(xml_report()))

    def test_manual_seed_and_another_file_accumulate_without_command_or_source_removal_deletions(self):
        manual=self.base/'manual.xml';manual.write_bytes(raw(xml_report()))
        import_export(manual,self.root,'Invented manual seed')
        downloaded=self.write(documents=('00012346',))
        self.worker.run_once(NOW);result=self.worker.run_once(NOW+timedelta(seconds=5))
        self.assertEqual(result['return_group_count'],2)
        downloaded.unlink()
        result=self.worker.run_once(NOW+timedelta(seconds=10))
        self.assertEqual(result['return_group_count'],2)
        self.assertFalse(result['published_history'])
        self.assertNotIn('PRIVATE',json.dumps(load_history(self.root)[1]))

    def test_partial_or_changed_files_wait_and_invalid_files_do_not_block_good_reports(self):
        path=self.write();self.worker.run_once(NOW)
        path.write_bytes(b'<incomplete')
        self.assertEqual(self.worker.run_once(NOW+timedelta(seconds=5))['pending_files'],1)
        bad=self.worker.run_once(NOW+timedelta(seconds=10))
        self.assertEqual(bad['state'],'partial')
        self.assertFalse((self.root/'automatic/latest.json').exists())
        self.write(name='202612RETRReport (1).xml',documents=('00012346',))
        self.worker.run_once(NOW+timedelta(seconds=15))
        good=self.worker.run_once(NOW+timedelta(seconds=20))
        self.assertEqual((good['state'],good['return_group_count']),('partial',1))
        path.write_bytes(raw(xml_report()))
        self.worker.run_once(NOW+timedelta(seconds=25));fixed=self.worker.run_once(NOW+timedelta(seconds=30))
        self.assertEqual((fixed['state'],fixed['return_group_count']),('checked',2))

    def test_duplicates_and_later_conflicting_prices_never_overwrite_a_previous_observation(self):
        self.write();self.worker.run_once(NOW);self.worker.run_once(NOW+timedelta(seconds=5))
        self.write('202612RETRReport (1).xml')
        self.worker.run_once(NOW+timedelta(seconds=10));duplicate=self.worker.run_once(NOW+timedelta(seconds=15))
        self.assertEqual((duplicate['source_count'],duplicate['observation_count']),(1,1))
        root=xml_report();child(root,'Return/Fee/SalePrice').text='100000.00'
        (self.inbox/'202612RETRReport (2).xml').write_bytes(raw(root))
        self.worker.run_once(NOW+timedelta(seconds=20));conflict=self.worker.run_once(NOW+timedelta(seconds=25))
        self.assertEqual((conflict['return_group_count'],conflict['observation_count'],conflict['unresolved_groups']),(1,2,1))
        self.assertEqual({r['sale_price']['amount'] for r in history_records(load_history(self.root)[1])},{'210000.25','100000.00'})

    def test_changing_reads_and_symlinks_are_rejected_without_reading_unrelated_files(self):
        target=self.write();expected=fingerprint(target)
        target.write_bytes(b'changed')
        with self.assertRaises(ValueError):stable_bytes(target,expected)
        source=self.base/'outside.xml';source.write_bytes(raw(xml_report()))
        link=self.inbox/'202612RETRReport (1).xml';link.symlink_to(source)
        (self.inbox/'unrelated.xml').write_text('PRIVATE UNRELATED FILE')
        (self.inbox/'202612RETRReport.xml.crdownload').write_text('partial download')
        result=self.worker.run_once(NOW)
        self.assertEqual(result['result_count'],2)
        self.assertEqual(result['error_count'],1)
        self.assertNotIn('PRIVATE',json.dumps(result))

    def test_corrupt_or_missing_history_pointers_stop_updates_and_preserve_versions(self):
        self.write();self.worker.run_once(NOW);self.worker.run_once(NOW+timedelta(seconds=5))
        path,_=load_history(self.root);before=path.read_bytes()
        (self.root/'automatic/latest.json').unlink()
        result=self.worker.run_once(NOW+timedelta(seconds=10))
        self.assertEqual(result['state'],'error');self.assertIn('pointer is missing',result['results'][0]['error'])
        self.assertFalse(result['published_history']);self.assertIsNone(result['changes'])
        self.assertEqual(result['error_count'],1)
        self.assertEqual(path.read_bytes(),before)

    def test_failed_publication_retries_without_marking_a_source_as_published(self):
        self.write();self.worker.run_once(NOW)
        with patch('watch_retr.save_history',side_effect=OSError('invented disk failure')):
            result=self.worker.run_once(NOW+timedelta(seconds=5))
        self.assertEqual(result['state'],'error')
        self.assertFalse(result['published_history'])
        self.assertFalse((self.root/'automatic/latest.json').exists())
        retry=self.worker.run_once(NOW+timedelta(seconds=10))
        self.assertEqual((retry['state'],retry['return_group_count']),('checked',1))

    def test_work_is_bounded_per_pass_and_missing_folders_or_intervals_stay_visible(self):
        for i in range(26):self.write(f'202612RETRReport ({i}).xml',(f'{i:08d}',))
        self.worker.run_once(NOW);limited=self.worker.run_once(NOW+timedelta(seconds=5))
        self.assertEqual((limited['return_group_count'],limited['pending_files']),(25,1))
        self.assertEqual(self.worker.run_once(NOW+timedelta(seconds=10))['return_group_count'],26)
        missing=StatePriceWorker(self.root,self.base/'missing',Lock(),5).run_once(NOW)
        self.assertEqual(missing['state'],'partial')
        self.assertEqual(missing['return_group_count'],26)
        for seconds in (True,0,4,301,1.5):
            with self.assertRaises(ValueError):StatePriceWorker(self.root,self.inbox,Lock(),seconds)

    def test_stop_prevents_scans_and_date_advancement_does_not_add_source_versions(self):
        self.worker.stop.set()
        with patch.object(self.worker,'run_once') as scan:
            self.worker.run();scan.assert_not_called()
        self.worker.stop.clear();self.write();self.worker.run_once(NOW);self.worker.run_once(NOW+timedelta(seconds=5))
        result=self.worker.run_once(NOW+timedelta(days=1))
        self.assertTrue(result['published_history'])
        self.assertEqual(result['observation_count'],1)
        self.assertEqual(result['changes']['new_variants'],0)


if __name__=='__main__':unittest.main()
