"""Check periodic ingestion decisions without starting threads, clocks or network calls."""

import sys
import unittest
from pathlib import Path
from threading import Lock
from unittest.mock import Mock, patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from update_worker import UpdateWorker


class UpdateWorkerTests(unittest.TestCase):
    def worker(self):
        app = Mock()
        app.refresh.return_value = {'counts':{'added':0,'removed':0,'changed':0,'unchanged':2},'audit_url':'/files/app/updates/example.json'}
        app.refresh_rates.return_value = {'state':'ready','benchmark':{'as_of_date':'2026-12-24'}}
        return UpdateWorker(app, Lock(), 24)

    def test_unchanged_catalog_does_not_download_or_claim_unchanged_content(self):
        worker = self.worker()
        with patch('update_worker.load_snapshot',return_value=(Path('unused'),{'resource_last_modified':'same'})), \
             patch('update_worker.read_resource',return_value={'resource_last_modified':'same'}):
            result = worker.check_dataset('mprop')
        worker.app.refresh.assert_not_called()
        self.assertEqual(result['state'],'catalog_unchanged')
        self.assertIn('source rows were not downloaded',result['note'])

    def test_changed_or_missing_sources_are_explicitly_refreshed(self):
        for missing in (False,True):
            worker = self.worker()
            with patch('update_worker.load_snapshot',side_effect=FileNotFoundError() if missing else None,
                       return_value=(Path('unused'),{'resource_last_modified':'older'})), \
                 patch('update_worker.read_resource',return_value={'resource_last_modified':'newer'}):
                result = worker.check_dataset('sales_2026')
            worker.app.refresh.assert_called_once_with({'dataset':'sales_2026'})
            self.assertEqual(result['state'],'downloaded')

    def test_one_failed_source_does_not_hide_other_checks_or_replace_data(self):
        worker = self.worker()
        with patch.object(worker,'check_dataset',side_effect=[ValueError('invented failure'),{'dataset':'conveyances','state':'catalog_unchanged'},{'dataset':'sales_2026','state':'catalog_unchanged'}]):
            status = worker.run_once()
        self.assertEqual(status['state'],'partial')
        self.assertEqual([item['state'] for item in status['results']],['error','catalog_unchanged','catalog_unchanged','checked'])
        self.assertIn('invented failure',status['results'][0]['error'])
        worker.app.refresh.assert_not_called()
        worker.app.refresh_rates.assert_called_once_with({})

    def test_stopped_worker_performs_no_network_or_refresh(self):
        worker = self.worker(); worker.stop.set()
        with patch.object(worker,'check_dataset') as check:
            worker.run()
            check.assert_not_called()
        worker.app.refresh_rates.assert_not_called()

    def test_previously_future_sales_are_retrieved_again_when_the_cutoff_advances(self):
        worker = self.worker()
        cached = {'resource_last_modified':'same','sales_period_profile':{'future_dated_rows':[{'sale_date':'2026-01-01'}]}}
        with patch('update_worker.load_snapshot',return_value=(Path('unused'),cached)), \
             patch('update_worker.read_resource',return_value={'resource_last_modified':'same'}):
            result = worker.check_dataset('sales_2026')
        self.assertEqual(result['state'],'downloaded')
        worker.app.refresh.assert_called_once_with({'dataset':'sales_2026'})

    def test_intervals_are_bounded_and_do_not_accept_booleans(self):
        for value in (0,-1,169,True,1.5):
            with self.assertRaises(ValueError): UpdateWorker(Mock(),Lock(),value)

    def test_future_transfers_trigger_a_new_frozen_cutoff_when_their_date_arrives(self):
        worker = self.worker()
        cached = {'resource_last_modified':'same','conveyance_profile':{'future_dated_rows':[{'source_calendar_date':'2026-01-01'}]}}
        with patch('update_worker.load_snapshot',return_value=(Path('unused'),cached)), \
             patch('update_worker.read_resource',return_value={'resource_last_modified':'same'}):
            result = worker.check_dataset('conveyances')
        self.assertEqual(result['state'],'downloaded')
        worker.app.refresh.assert_called_once_with({'dataset':'conveyances'})


if __name__ == '__main__': unittest.main()
