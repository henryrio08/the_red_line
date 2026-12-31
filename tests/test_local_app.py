"""Exercise the local browser service with invented files and the real exporters."""

import base64
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch
from urllib.parse import unquote

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))

from local_app import LocalApp
from download_properties import download
from property_sources import PROPERTY_FIELDS
from test_property_download import FakeAPI
from test_evidence_packet import SUBJECT, OTHER, fixture_report, notes_example
from test_property_lookup import property_row, write_csv


class LocalAppTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.app = LocalApp(self.root/'reports', self.root/'snapshots', self.root/'history', self.root/'rates',
                            self.root/'hmda.csv',self.root/'local-rates')
        original = self.app.output/'reports'/'original'
        original.mkdir(parents=True)
        self.report = fixture_report(original)
        self.relative = self.report.relative_to(self.app.reports).as_posix()

    def path_from_url(self, url):
        return self.app.file_path(unquote(url.removeprefix('/files/')))

    def test_search_keeps_ambiguous_matches_and_retrieval_date(self):
        path = self.root/'properties.csv'
        write_csv(path, PROPERTY_FIELDS, [property_row(), property_row(OTHER)])
        with patch('local_app.load_snapshot', return_value=(path, {'retrieved_at_utc':'2026-12-28T00:00:00Z'})):
            result = self.app.search('N EXAMPLE')
            self.assertEqual(result['total'], 2)
            self.assertEqual([row['taxkey'] for row in result['matches']], [SUBJECT, OTHER])
            self.assertIn('2026-12-28', result['retrieved_at_utc'])
            with self.assertRaises(ValueError): self.app.search('a')

    def test_map_labels_have_checked_source_identity_and_validate_before_loading(self):
        path=self.root/'labels.csv';write_csv(path,PROPERTY_FIELDS,[property_row()])
        from hmda import file_sha256
        metadata={'csv_sha256':file_sha256(path),'snapshot_id':'invented-label-source',
                  'resource_last_modified':'2026-12-01','retrieved_at_utc':'2026-12-28T00:00:00Z'}
        with patch('local_app.load_snapshot',return_value=(path,metadata)) as load:
            result=self.app.map_labels([SUBJECT])
            self.assertEqual(result['snapshot_id'],metadata['snapshot_id'])
            self.assertEqual(result['properties'][0]['taxkey'],SUBJECT)
            load.reset_mock()
            with self.assertRaises(ValueError):self.app.map_labels(['bad'])
            load.assert_not_called()

    def test_map_selection_projects_geometry_and_failed_location_keeps_facts_and_reports(self):
        path=self.root/'properties.csv';write_csv(path,PROPERTY_FIELDS,[property_row()])
        meta={'snapshot_id':'invented','resource_last_modified':'2026-12-01','retrieved_at_utc':'2026-12-28T00:00:00Z'}
        before=self.report.read_bytes()
        geometry={'type':'FeatureCollection','features':[{'type':'Feature','geometry':{'type':'Polygon','coordinates':[]},'properties':{'OWNER':'never return'}}]}
        with patch('local_app.load_snapshot',return_value=(path,meta)), patch('local_app.build_history',return_value={'cards':[]}), patch('local_app.download_parcel',return_value=(geometry,{'source':'invented'})):
            result=self.app.map_property({'taxkey':SUBJECT})
            self.assertEqual(result['taxkey'],SUBJECT);self.assertNotIn('OWNER',str(result))
            self.assertEqual(result['geometry']['features'][0]['properties'],{'taxkey':SUBJECT})
            for invalid in ({'taxkey':SUBJECT,'extra':1},{'taxkey':'bad'},{}):
                with self.assertRaises(ValueError):self.app.map_property(invalid)
        with patch('local_app.load_snapshot',return_value=(path,meta)), patch('local_app.build_history',return_value={'cards':[]}), patch('local_app.download_parcel',side_effect=OSError('invented outage')):
            result=self.app.map_property({'taxkey':SUBJECT})
            self.assertIsNone(result['geometry']);self.assertIn('outage',result['geometry_error']);self.assertEqual(result['property']['TAXKEY'],SUBJECT)
        frozen=self.app.map_report(self.relative)
        self.assertEqual(frozen['taxkey'],SUBJECT);self.assertEqual(self.report.read_bytes(),before)

    def test_new_reports_keep_old_pairs_and_failed_builds_leave_no_partial_report(self):
        before = self.report.read_bytes()
        def build(key, snapshots, staged, history, sales_year):
            staged.mkdir(parents=True)
            with tempfile.TemporaryDirectory(dir=self.root) as fixture:
                original = fixture_report(Path(fixture))
                for source in (original, original.with_suffix('.html')):
                    (staged/source.name).write_bytes(source.read_bytes())
                return staged/original.with_suffix('.html').name, staged/original.name
        with patch('local_app.build_report', side_effect=build):
            first = self.app.create_report({'taxkey':SUBJECT, 'sales_year':2026})
            second = self.app.create_report({'taxkey':SUBJECT, 'sales_year':2026})
        self.assertNotEqual(first['report'], second['report'])
        self.assertTrue(self.path_from_url(first['report_url']).is_file())
        self.assertEqual(self.report.read_bytes(), before)
        files = set(self.app.output.rglob('*'))
        with patch('local_app.build_report', side_effect=ValueError('invented invalid source')):
            with self.assertRaises(ValueError): self.app.create_report({'taxkey':SUBJECT, 'sales_year':2026})
        self.assertEqual(set(self.app.output.rglob('*')), files)
        for payload in ({'taxkey':SUBJECT,'sales_year':True}, {'taxkey':SUBJECT,'sales_year':2099},
                        {'taxkey':SUBJECT,'sales_year':2026,'extra':'unexpected'}):
            with self.assertRaises(ValueError): self.app.create_report(payload)

    def test_real_editor_and_packet_preserve_notes_bytes_and_original_files(self):
        before = self.report.read_bytes()
        editor = self.app.create_editor({'report':self.relative, 'comparison_taxkeys':[OTHER]})
        self.assertIn('notes_editor.html', editor['editor_url'])
        self.assertIn(SUBJECT, self.path_from_url(editor['editor_url']).read_text())
        notes = notes_example(); notes['purpose'] = 'Invented Unicode notes 😀'
        raw = b'\xef\xbb\xbf'+json.dumps(notes, ensure_ascii=False, indent=2).encode('utf-8')+b'\r\n'
        result = self.app.create_packet({'report':self.relative, 'comparison_taxkeys':[OTHER],
                                        'notes_base64':base64.b64encode(raw).decode('ascii')})
        with zipfile.ZipFile(self.path_from_url(result['zip_url'])) as archive:
            self.assertEqual(archive.read('user_notes.json'), raw)
            self.assertEqual(archive.read(self.report.name), before)
            manifest = json.loads(archive.read('manifest.json'))
            self.assertEqual(manifest['included_comparison_taxkeys'], [OTHER])
        self.assertEqual(self.report.read_bytes(), before)
        self.assertTrue(result['notes_included'])
        self.assertFalse(any(path.name.startswith('.incoming-') for path in self.app.output.iterdir()))

    def test_wrong_notes_and_subsets_preserve_all_previous_outputs(self):
        initial = self.app.create_packet({'report':self.relative})
        before = self.path_from_url(initial['zip_url']).read_bytes()
        wrong = {**notes_example(), 'subject_taxkey':'9999999999'}
        for extra in ({'notes_base64':base64.b64encode(json.dumps(wrong).encode()).decode()},
                      {'notes_base64':'!bad-base64!'}, {'notes_base64':'a'*2796205},
                      {'comparison_taxkeys':OTHER}, {'comparison_taxkeys':['9999999999']}):
            with self.assertRaises(ValueError): self.app.create_packet({'report':self.relative, **extra})
        for raw in (b'{bad', b'\xff'):
            with self.assertRaisesRegex(ValueError, 'Notes must contain a valid JSON document'):
                self.app.create_packet({'report':self.relative,'notes_base64':base64.b64encode(raw).decode()})
        self.assertEqual(self.path_from_url(initial['zip_url']).read_bytes(), before)
        self.assertEqual(len(list((self.app.output/'packets').iterdir())), 1)

    def test_file_routes_reject_traversal_hidden_files_and_symlink_escapes(self):
        secret = self.root/'outside.json'; secret.write_text('private test text')
        (self.app.output/'outside.json').symlink_to(secret)
        for relative in ('../outside.json', '/outside.json', 'app/.hidden', 'app/outside.json',
                         'app/reports/../../outside.json', 'app\\outside.json'):
            with self.assertRaises(ValueError): self.app.file_path(relative)
        for relative in ('app/outside.json', 'app/reports/original/packet.html'):
            with self.assertRaises(ValueError): self.app.checked_report(relative)

    def test_data_status_distinguishes_missing_corrupt_and_ready_without_refresh(self):
        def load(name, unused):
            if name == 'mprop': return self.root/'unused', {'row_count':2,'snapshot_id':'invented',
                'resource_last_modified':'2026-12-01','retrieved_at_utc':'2026-12-28T00:00:00Z'}
            if name == 'sales_2024': raise ValueError('invented checksum mismatch')
            raise FileNotFoundError('missing test snapshot')
        with patch('local_app.load_snapshot', side_effect=load):
            result = self.app.data_status()
        states = {item['dataset']:item['state'] for item in result['datasets']}
        self.assertEqual(states, {'mprop':'ready','conveyances':'missing','sales_2024':'invalid','sales_2025':'missing','sales_2026':'missing'})

    def test_refresh_audits_changes_and_failed_acquisition_preserves_prior_state(self):
        api = FakeAPI()
        def acquire(name, root, refresh):
            return download(name, root, refresh, fetch=api, page_size=2)
        with patch('local_app.download', side_effect=acquire):
            first = self.app.refresh({'dataset':'mprop'})
            self.assertIsNone(first['counts'])
            api.rows[0]['YR_ASSMT'] = '2026'
            second = self.app.refresh({'dataset':'mprop'})
        self.assertEqual(second['counts'], {'added':0,'removed':0,'changed':1,'unchanged':2})
        self.assertTrue(self.path_from_url(second['audit_url']).is_file())
        pointer = (self.app.snapshots/'mprop/latest.json').read_bytes()
        before = self.report.read_bytes()
        with patch('local_app.download', side_effect=ValueError('invented source failure')):
            with self.assertRaises(ValueError): self.app.refresh({'dataset':'mprop'})
        self.assertEqual((self.app.snapshots/'mprop/latest.json').read_bytes(), pointer)
        self.assertEqual(self.report.read_bytes(), before)
        self.assertEqual(len(list((self.app.output/'updates').glob('*.json'))), 2)
        with self.assertRaises(ValueError): self.app.refresh({'dataset':'outside'})

    def test_context_preparation_uses_frozen_comparisons_and_rejects_changed_sources(self):
        original = json.loads(self.report.read_text())
        def source(name, unused):
            field = 'mprop_csv_sha256' if name == 'mprop' else 'sales_csv_sha256'
            return self.root/'unused', {'csv_sha256':original['comparison_homes']['inputs'][field]}
        with patch('local_app.load_snapshot', side_effect=source), patch('local_app.download_archive') as archive, \
             patch('local_app.prepare_locations') as locations, patch.object(self.app,'create_report',return_value={'result':'new report'}) as build:
            result = self.app.prepare_context({'report':self.relative})
            self.assertEqual(result, {'result':'new report'})
            archive.assert_called_once_with(self.app.history)
            locations.assert_called_once_with(original['comparison_homes'], self.app.history)
            build.assert_called_once_with({'taxkey':SUBJECT,'sales_year':2026})
        with patch('local_app.load_snapshot', return_value=(self.root/'unused',{'csv_sha256':'changed'})), \
             patch('local_app.download_archive') as archive:
            with self.assertRaisesRegex(ValueError,'Source data changed'): self.app.prepare_context({'report':self.relative})
            archive.assert_not_called()

    def test_library_reopens_exact_context_and_counts_invalid_pairs(self):
        for name in ('valid','broken'):
            folder = self.app.output/'reports'/name; folder.mkdir()
            for source in (self.report,self.report.with_suffix('.html')):
                (folder/source.name).write_bytes(source.read_bytes())
        (self.app.output/'reports'/'broken'/self.report.with_suffix('.html').name).write_text('corrupt')
        result = self.app.library()
        self.assertEqual(len(result['reports']), 1)
        self.assertEqual(result['reports'][0]['subject_taxkey'], SUBJECT)
        self.assertEqual(result['reports'][0]['sales_year'], 2026)
        self.assertEqual(result['unavailable'], 1)
        self.assertEqual(self.path_from_url(result['reports'][0]['audit_url']).read_bytes(), self.report.read_bytes())

    def test_national_benchmark_is_dated_and_missing_is_distinct(self):
        self.assertEqual(self.app.rates_status(), {'state':'missing'})
        from test_mortgage_rates import EXAMPLE
        from mortgage_rates import download_pmms
        def acquire(root, refresh): return download_pmms(root, refresh, fetch=lambda:EXAMPLE)
        with patch('local_app.download_pmms',side_effect=acquire):
            result = self.app.refresh_rates({})
        self.assertEqual(result['state'], 'ready')
        self.assertEqual(result['benchmark']['as_of_date'], '2026-12-24')
        self.assertIn('No verified current neighborhood quote feed', result['local_quotes'])
        with self.assertRaises(ValueError): self.app.refresh_rates({'address':'should not be sent'})

    @unittest.skipUnless(shutil.which('node'), 'Node is optional for file/text transport checks')
    def test_browser_file_and_paste_payloads_keep_their_declared_bytes_through_export(self):
        run = subprocess.run([shutil.which('node'), str(Path(__file__).with_name('check_app_notes.cjs'))],
                             input=json.dumps({'notes':notes_example()}), text=True, capture_output=True, check=True)
        result = json.loads(run.stdout)
        for kind in ('file','pasted'):
            packet = self.app.create_packet({'report':self.relative,'notes_base64':result[kind+'_base64']})
            with zipfile.ZipFile(self.path_from_url(packet['zip_url'])) as archive:
                self.assertEqual(archive.read('user_notes.json'), result[kind+'_text'].encode('utf-8'))
                self.assertIn('User-supplied observations — unverified', archive.read('packet.html').decode('utf-8'))

    @unittest.skipUnless(shutil.which('node'), 'Node is optional for report workflow checks')
    def test_browser_report_switch_preserves_notes_until_explicit_choice(self):
        run = subprocess.run([shutil.which('node'), str(Path(__file__).with_name('check_app_workflow.cjs'))],
                             text=True, capture_output=True, check=True)
        self.assertIn('report workflow checks passed', run.stdout)

    def test_historical_rates_require_local_input_and_never_relabel_a_stale_summary(self):
        self.assertEqual(self.app.local_rates_status(),{'state':'missing','input_available':False})
        with self.assertRaisesRegex(ValueError,'Save the 2024 Milwaukee'):self.app.build_historical_rates({})
        from test_local_mortgage_rates import rate_row, write_rows
        write_rows(self.app.hmda_file,[rate_row('6') for _ in range(20)])
        result=self.app.build_historical_rates({})
        self.assertEqual(result['state'],'ready')
        self.assertEqual(result['summary']['year'],'2024')
        self.assertEqual(result['summary']['county']['mean_percent'],'6.000')
        self.assertEqual(json.loads(self.path_from_url(result['audit_url']).read_bytes()),result['summary'])
        write_rows(self.app.hmda_file,[rate_row('8') for _ in range(20)])
        self.assertEqual(self.app.local_rates_status()['state'],'invalid')
        with self.assertRaises(ValueError):self.app.build_historical_rates({'year':2026})

    def test_transfer_watch_is_bounded_dated_and_does_not_download_on_read(self):
        from test_conveyances import TransferAPI, transfer
        self.assertEqual(self.app.transfer_watch(),{'state':'missing'})
        api = TransferAPI()
        api.rows = [transfer(i+1,f'{i:010d}',when='2026-01-01') for i in range(23)]
        api.rows.append(transfer(24,'9999999999',when='2099-12-30'))
        def acquire(name,root,refresh):return download(name,root,refresh,fetch=api,page_size=50)
        with patch('local_app.download',side_effect=acquire):
            baseline = self.app.refresh({'dataset':'conveyances'})
        audit = json.loads(self.path_from_url(baseline['audit_url']).read_bytes())
        self.assertIsNone(audit['counts'])
        self.assertEqual(audit['conveyance_profile']['date_counts']['future'],1)
        with patch('local_app.download') as network:
            result = self.app.transfer_watch()
            self.assertEqual(result['matching_count'],23)
            self.assertEqual(len(result['rows']),20)
            self.assertEqual(result['rows'][0]['conveyance_month'],'2026-01')
            self.assertEqual(self.app.transfer_watch('0000000007')['matching_count'],1)
            network.assert_not_called()
        with self.assertRaises(ValueError):self.app.transfer_watch('a'*101)
        path = self.app.snapshots/'conveyances'/result['snapshot_id']/'records.csv'
        path.write_bytes(path.read_bytes()+b'corruption')
        self.assertEqual(self.app.transfer_watch()['state'],'invalid')

    def test_state_prices_read_selected_exports_without_remote_requests_or_parcel_allocations(self):
        from import_retr import import_export
        from test_retr_import import xml_report, raw
        self.assertEqual(self.app.state_prices(),{'state':'missing'})
        source=self.root/'public.xml';source.write_bytes(raw(xml_report(('00012345','00012346'))))
        path,snapshot=import_export(source,self.app.retr,'Two invented returns, not complete coverage')
        with patch('local_app.download') as remote:
            result=self.app.state_prices('00012345')
            remote.assert_not_called()
        self.assertEqual(result['matching_count'],1)
        self.assertEqual(result['rows'][0]['sale_price']['amount'],'210000.25')
        self.assertNotIn('sale_price',result['rows'][0]['parcels'][0])
        self.assertEqual(json.loads(self.path_from_url(result['audit_url']).read_bytes()),snapshot)
        self.assertEqual(result['summary']['declared_selection'],'Two invented returns, not complete coverage')
        self.assertNotIn('records',result['summary'])
        with self.assertRaises(ValueError):self.app.state_prices('x'*101)
        other=LocalApp(self.root/'other-reports',retr_dir=self.app.retr)
        self.assertIsNone(other.state_prices()['audit_url'])
        path.write_bytes(path.read_bytes()+b'changed')
        self.assertEqual(self.app.state_prices()['state'],'invalid')

    def test_automatic_history_is_shown_with_all_conflicts_and_never_falls_back_after_corruption(self):
        from threading import Lock
        from datetime import timedelta
        from watch_retr import StatePriceWorker
        from test_retr_import import raw,xml_report,child
        from test_retr_history import NOW
        inbox=self.root/'inbox';inbox.mkdir()
        (inbox/'202612RETRReport.xml').write_bytes(raw(xml_report()))
        other=xml_report();child(other,'Return/Fee/SalePrice').text='123000.00'
        (inbox/'202612RETRReport (1).xml').write_bytes(raw(other))
        worker=StatePriceWorker(self.app.retr,inbox,Lock(),5)
        worker.run_once(NOW);worker.run_once(NOW+timedelta(seconds=5))
        result=self.app.state_prices('00012345')
        self.assertEqual(result['view_mode'],'accumulated_observations')
        self.assertEqual(result['matching_count'],2)
        self.assertEqual(result['summary']['unresolved_groups'],1)
        self.assertNotIn('groups',result['summary']);self.assertNotIn('sources',result['summary'])
        self.assertTrue(all('unresolved source versions; no current version selected' in row['review_flags'] for row in result['rows']))
        self.assertEqual(json.loads(self.path_from_url(result['audit_url']).read_bytes())['observation_count'],2)
        (self.app.retr/'automatic/latest.json').unlink()
        self.assertEqual(self.app.state_prices()['state'],'invalid')


if __name__ == '__main__':
    unittest.main()
