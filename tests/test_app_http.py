"""Release checks through a real loopback server, invented sources and real builders."""
import base64
import hashlib
import http.client
import io
import json
import re
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path
from contextlib import closing
from threading import Thread
from unittest.mock import patch
from urllib.parse import quote

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from download_properties import download
from local_app import LocalApp
from serve import AppHandler, AppServer
from test_comparison_homes import home, sale
from test_evidence_packet import SUBJECT, OTHER, THIRD, notes_example
from test_property_download import FakeAPI
from test_sales_periods import SalesAPI


class AppHTTPTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.app = LocalApp(self.root/'reports', self.root/'snapshots', self.root/'history',
                            self.root/'rates', self.root/'hmda.csv', self.root/'local-rates')
        self.server = AppServer(0, self.app)
        self.addCleanup(self.server.server_close)
        self.thread = Thread(target=self.server.serve_forever, kwargs={'poll_interval':.01}, daemon=True)
        self.thread.start()
        self.addCleanup(self.stop_server)
        self.port = self.server.server_address[1]
        self.origin = f'http://127.0.0.1:{self.port}'

    def stop_server(self):
        self.server.shutdown()
        self.thread.join(timeout=5)
        self.assertFalse(self.thread.is_alive(), 'Release check server did not stop')

    def read(self, path, payload=None, **extra_headers):
        headers = {'Origin':self.origin, **extra_headers}
        raw = None if payload is None else json.dumps(payload).encode('utf-8')
        if raw is not None: headers['Content-Type'] = 'application/json'
        with closing(http.client.HTTPConnection('127.0.0.1', self.port, timeout=5)) as connection:
            connection.request('GET' if payload is None else 'POST', path, body=raw, headers=headers)
            response = connection.getresponse()
            body = response.read()
            self.assertEqual(int(response.getheader('Content-Length')), len(body))
            self.assertEqual(response.getheader('X-Content-Type-Options'), 'nosniff')
            return response.status, dict(response.getheaders()), body

    def api(self, path, payload=None, expected=200, **headers):
        status, response_headers, body = self.read(path, payload, **headers)
        self.assertEqual(status, expected, body)
        self.assertIn('application/json', response_headers['Content-Type'])
        return json.loads(body)

    def seed_sources(self):
        properties = FakeAPI()
        properties.rows = [{**home(key), '_id':i} for i,key in enumerate((SUBJECT, OTHER, THIRD), 1)]
        download('mprop', self.app.snapshots, fetch=properties, page_size=2)
        sales = SalesAPI(2026)
        sales.rows = []
        for i,key in enumerate((OTHER, THIRD), 1):
            row = sale(key, str(i), Sale_date='01/02/2026', SoldasVacantFlag='0')
            row.pop('SoldAsVacantLand'); row['_id']=i; sales.rows.append(row)
        download('sales_2026', self.app.snapshots, fetch=sales, page_size=2)

    def test_fresh_install_assets_missing_sources_and_local_boundaries(self):
        with patch.object(AppHandler, 'log_message'):
            status, headers, html = self.read('/')
            self.assertEqual(status, 200)
            self.assertEqual(headers['X-Frame-Options'], 'DENY')
            assets = re.findall(rb'(?:src|href)="(/assets/[^\"]+)"', html)
            self.assertEqual(len(assets), 6)
            for asset in assets:
                status, _, body = self.read(asset.decode('ascii'))
                self.assertEqual(status, 200); self.assertTrue(body)
            state = self.api('/api/status')
            self.assertTrue(all(item['state']=='missing' for item in state['datasets']))
            self.assertEqual(state['automatic_updates'], {'enabled':False})
            self.assertEqual(self.api('/api/reports')['reports'], [])
            self.assertIn('missing', self.api('/api/search?q=EXAMPLE', expected=400)['error'].lower())
            self.api('/api/reports', {'taxkey':SUBJECT,'sales_year':2026}, expected=403, Origin='https://other.example')
            self.api('/api/status', expected=403, Host='other.example')
            self.api('/data/raw/private.csv', expected=404)
            self.assertEqual(list(self.root.iterdir()), [])

    def test_search_report_editor_and_downloaded_packet_reconcile_and_reject_wrong_notes(self):
        self.seed_sources()
        with patch.object(AppHandler, 'log_message'):
            matches = self.api('/api/search?q='+quote('100 North Example Street'))
            self.assertEqual(matches['total'], 3)
            exact = self.api('/api/search?q=001-2345-678')
            self.assertEqual([item['taxkey'] for item in exact['matches']], [SUBJECT])
            labels = self.api('/api/map/labels?taxkeys='+SUBJECT+','+OTHER)
            self.assertEqual(len(labels['properties']), 2)
            with patch('local_app.download_parcel', side_effect=TimeoutError('Invented unavailable city geometry')):
                selected = self.api('/api/map/property', {'taxkey':SUBJECT}, expected=201)
            self.assertEqual(selected['taxkey'], SUBJECT)
            self.assertIsNone(selected['geometry'])
            self.assertIn('unavailable', selected['geometry_error'])
            result = self.api('/api/reports', {'taxkey':SUBJECT,'sales_year':2026}, expected=201)
            report = self.api(result['audit_url'])
            report_bytes = self.read(result['audit_url'])[2]
            html_bytes = self.read(result['report_url'])[2]
            self.assertEqual(hashlib.sha256(html_bytes).hexdigest(), report['report_sha256'])
            self.assertEqual(self.api('/api/reports')['reports'][0]['report'], result['report'])
            editor = self.api('/api/editors', {'report':result['report']}, expected=201)
            status, headers, body = self.read(editor['editor_url'])
            self.assertEqual((status,headers['X-Frame-Options']), (200,'SAMEORIGIN'))
            self.assertIn(b'Import notes file', body); self.assertIn(b'Or paste notes JSON', body)
            notes = notes_example(); notes['purpose'] = 'INVENTED release check: emoji 😀 and <b>plain text</b>'
            raw = b'\xef\xbb\xbf'+json.dumps(notes, ensure_ascii=False, indent=2).encode('utf-8')+b'\r\n'
            packet = self.api('/api/packets', {'report':result['report'],
                              'notes_base64':base64.b64encode(raw).decode('ascii')}, expected=201)
            status, headers, downloaded = self.read(packet['zip_url'])
            self.assertEqual(status, 200)
            self.assertTrue(headers['Content-Disposition'].startswith('attachment; filename="'))
            with zipfile.ZipFile(io.BytesIO(downloaded)) as archive:
                self.assertIsNone(archive.testzip())
                manifest = json.loads(archive.read('manifest.json'))
                self.assertEqual(set(archive.namelist()), set(manifest['files'])|{'manifest.json'})
                for name,identity in manifest['files'].items():
                    contents = archive.read(name)
                    self.assertEqual({'bytes':len(contents),'sha256':hashlib.sha256(contents).hexdigest()}, identity)
                self.assertEqual(archive.read('user_notes.json'), raw)
                self.assertEqual(archive.read(Path(result['report']).name), report_bytes)
                self.assertEqual(archive.read(Path(result['report']).with_suffix('.html').name), html_bytes)
                self.assertIn(b'&lt;b&gt;plain text&lt;/b&gt;', archive.read('packet.html'))
            before = set(self.app.output.rglob('*'))
            wrong = {**notes, 'subject_taxkey':'9999999999'}
            for invalid in (b'{bad',json.dumps(wrong).encode('utf-8')):
                self.api('/api/packets', {'report':result['report'],
                         'notes_base64':base64.b64encode(invalid).decode('ascii')}, expected=400)
                self.assertEqual(set(self.app.output.rglob('*')), before)
                self.assertEqual(self.read(packet['zip_url'])[2], downloaded)
            second = self.api('/api/reports', {'taxkey':SUBJECT,'sales_year':2026}, expected=201)
            self.assertNotEqual(result['report'], second['report'])
            self.assertEqual(self.read(result['audit_url'])[2], report_bytes)
            self.assertEqual(self.read(result['report_url'])[2], html_bytes)
            self.assertFalse(any(path.name.startswith(('.incoming-','.report-','.packet-')) for path in self.app.output.rglob('*')))


if __name__ == '__main__':
    unittest.main()
