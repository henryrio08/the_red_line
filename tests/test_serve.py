"""Check HTTP routing and local-origin boundaries without opening a network listener."""

import io
import json
import sys
import unittest
from email.message import Message
from pathlib import Path
from threading import Lock
from types import SimpleNamespace
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from serve import AppHandler, AppServer


class ServerTests(unittest.TestCase):
    def test_windows_port_is_exclusive_before_the_standard_server_binds(self):
        for platform in ('win32','darwin'):
            with self.subTest(platform=platform), patch('serve.sys.platform',platform), \
                 patch('serve.socket.SO_EXCLUSIVEADDRUSE',12345,create=True), \
                 patch('serve.ThreadingHTTPServer.server_bind') as bind:
                server=object.__new__(AppServer);server.socket=Mock()
                def verify_order(instance):
                    if platform=='win32':
                        self.assertFalse(instance.allow_reuse_address)
                        instance.socket.setsockopt.assert_called_once_with(__import__('socket').SOL_SOCKET,12345,1)
                    else:instance.socket.setsockopt.assert_not_called()
                bind.side_effect=lambda:verify_order(server)
                server.server_bind();bind.assert_called_once_with()
                self.assertFalse(server.allow_reuse_port)

    def handler(self, path, raw=b'{}', **headers):
        handler = object.__new__(AppHandler)
        handler.path = path
        handler.server = SimpleNamespace(server_address=('127.0.0.1',8767), app=Mock(), build_lock=Lock())
        handler.headers = Message()
        for name, value in {'Host':'127.0.0.1:8767','Origin':'http://127.0.0.1:8767',
                            'Content-Type':'application/json','Content-Length':str(len(raw)),**headers}.items():
            if value is not None: handler.headers[name] = value
        handler.rfile = io.BytesIO(raw)
        handler.send_json = Mock()
        handler.send_bytes = Mock()
        return handler

    def test_foreign_hosts_and_post_origins_are_rejected_before_services_run(self):
        for extra in ({'Host':'other.example:8767'}, {'Origin':None}, {'Origin':'https://other.example'},
                      {'Sec-Fetch-Site':'cross-site'}, {'Host':'localhost:8767'}):
            handler = self.handler('/api/reports', **extra); handler.do_POST()
            self.assertEqual(handler.send_json.call_args.args[0], 403)
            self.assertEqual(handler.server.app.mock_calls, [])
        handler = self.handler('/api/status', Host='other.example:8767'); handler.do_GET()
        self.assertEqual(handler.send_json.call_args.args[0], 403)
        self.assertEqual(handler.server.app.mock_calls, [])

    def test_post_limits_and_malformed_input_do_not_reach_builders(self):
        for raw, extra, expected in ((b'{}',{'Content-Type':'text/plain'},400),
                                    (b'{}',{'Content-Length':'99999999'},413),
                                    (b'{}',{'Content-Length':'-1'},413),
                                    (b'{}',{'Transfer-Encoding':'chunked'},400),
                                    (b'{}',{'Content-Length':'3'},400), (b'{bad',{},400), (b'[]',{},400)):
            handler = self.handler('/api/reports', raw, **extra); handler.do_POST()
            self.assertEqual(handler.send_json.call_args.args[0], expected)
            self.assertEqual(handler.server.app.mock_calls, [])
            self.assertTrue(handler.close_connection)

    def test_each_valid_action_uses_its_own_service_and_returns_created(self):
        for route, name in (('/api/reports','create_report'),('/api/map/property','map_property'),('/api/editors','create_editor'),
                            ('/api/packets','create_packet'),('/api/refresh','refresh'),
                            ('/api/rates/refresh','refresh_rates'),('/api/context','prepare_context'),
                            ('/api/rates/historical','build_historical_rates')):
            handler = self.handler(route, b'{"report":"invented"}')
            getattr(handler.server.app, name).return_value = {'result':'example'}
            handler.do_POST()
            getattr(handler.server.app, name).assert_called_once_with({'report':'invented'})
            handler.send_json.assert_called_once_with(201, {'result':'example'})

    def test_errors_are_readable_and_missing_sources_are_distinct(self):
        for error in (ValueError('invented bad data'), FileNotFoundError('invented missing data')):
            handler = self.handler('/api/reports')
            handler.server.app.create_report.side_effect = error
            handler.do_POST()
            code, result = handler.send_json.call_args.args
            self.assertEqual(code, 400)
            self.assertIn('Local data is missing' if isinstance(error, FileNotFoundError) else 'invented bad data', result['error'])

    def test_search_queries_are_decoded_but_not_silently_merged(self):
        handler = self.handler('/api/search?q=N%20EXAMPLE')
        handler.server.app.search.return_value = {'matches':[]}
        handler.do_GET()
        handler.server.app.search.assert_called_once_with('N EXAMPLE')
        handler.send_json.assert_called_once_with(200, {'matches':[]})
        for path in ('/api/search', '/api/search?q=one&q=two', '/api/search?q=one&extra=two'):
            handler = self.handler(path); handler.do_GET()
            self.assertEqual(handler.send_json.call_args.args[0], 400)
            self.assertEqual(handler.server.app.mock_calls, [])

    def test_map_reads_validate_single_query_before_services(self):
        for path,name,value in [('/api/map/layers','map_layers',None),
                                ('/api/map/view?bbox=-87.963,43.045,-87.961,43.047','map_view',['-87.963','43.045','-87.961','43.047']),
                                ('/api/map/report?report=app%2Freports%2Fone.json','map_report','app/reports/one.json')]:
            handler=self.handler(path);getattr(handler.server.app,name).return_value={'ready':True};handler.do_GET()
            if value is None:getattr(handler.server.app,name).assert_called_once_with()
            else:getattr(handler.server.app,name).assert_called_once_with(value)
            handler.send_json.assert_called_once_with(200,{'ready':True})
        for path in ['/api/map/view','/api/map/view?bbox=a&bbox=b','/api/map/report?report=a&other=b','/api/map/view?bbox=a&other=', '/api/map/view?bbox=a&refresh=', '/api/map/view?bbox=a&refresh=1&refresh=1', '/api/map/view?bbox=a&refresh=0']:
            handler=self.handler(path);handler.do_GET();self.assertEqual(handler.send_json.call_args.args[0],400)
            self.assertEqual(handler.server.app.mock_calls,[])

    def test_map_refresh_is_explicit_and_bounded_by_the_same_service(self):
        handler=self.handler('/api/map/view?bbox=-87.963,43.045,-87.961,43.047&refresh=1')
        handler.server.app.map_view.return_value={'state':'loading'};handler.do_GET()
        handler.server.app.map_view.assert_called_once_with(['-87.963','43.045','-87.961','43.047'],refresh=True)
        handler.send_json.assert_called_once_with(200,{'state':'loading'})

    def test_map_labels_require_one_bounded_key_query(self):
        handler=self.handler('/api/map/labels?taxkeys=0012345678%2C0012345679')
        handler.server.app.map_labels.return_value={'properties':[]};handler.do_GET()
        handler.server.app.map_labels.assert_called_once_with(['0012345678','0012345679'])
        for path in ('/api/map/labels','/api/map/labels?taxkeys=a&taxkeys=b','/api/map/labels?taxkeys=a&extra='):
            handler=self.handler(path);handler.do_GET()
            self.assertEqual(handler.send_json.call_args.args[0],400)
            self.assertEqual(handler.server.app.mock_calls,[])

    def test_generated_file_requests_go_through_the_restricted_resolver(self):
        handler = self.handler('/files/app/%2e%2e/outside.json')
        handler.server.app.file_path.side_effect = ValueError('Invalid generated-file path')
        handler.do_GET()
        handler.server.app.file_path.assert_called_once_with('app/../outside.json')
        self.assertEqual(handler.send_json.call_args.args[0], 400)
        handler = self.handler('/data/raw/private.csv'); handler.do_GET()
        self.assertEqual(handler.send_json.call_args.args[0], 404)
        self.assertEqual(handler.server.app.mock_calls, [])

    def test_embedded_owned_html_keeps_same_origin_frame_policy(self):
        for frameable,expected in ((False,'DENY'),(True,'SAMEORIGIN')):
            handler=self.handler('/');handler.send_response=Mock();handler.send_header=Mock();handler.end_headers=Mock();handler.wfile=io.BytesIO()
            AppHandler.send_bytes(handler,200,b'invented','text/html',frameable=frameable)
            handler.send_header.assert_any_call('X-Frame-Options',expected)
            self.assertEqual(handler.wfile.getvalue(),b'invented')

    def test_status_shows_automatic_mode_without_enabling_it_from_a_browser_request(self):
        handler = self.handler('/api/status')
        handler.server.app.data_status.return_value = {'datasets':[]}
        handler.do_GET()
        handler.send_json.assert_called_once_with(200, {'datasets':[],'automatic_updates':{'enabled':False}})
        handler = self.handler('/api/status')
        handler.server.app.data_status.return_value = {'datasets':[]}
        handler.server.updates = SimpleNamespace(status={'enabled':True,'state':'partial','results':[]})
        handler.do_GET()
        self.assertEqual(handler.send_json.call_args.args[1]['automatic_updates']['state'], 'partial')

    def test_transfer_search_allows_empty_filters_and_rejects_ambiguous_queries(self):
        for path, query in [('/api/transfers',''),('/api/transfers?q=',''),('/api/transfers?q=W%20EXAMPLE','W EXAMPLE')]:
            handler = self.handler(path)
            handler.server.app.transfer_watch.return_value = {'state':'missing'}
            handler.do_GET()
            handler.server.app.transfer_watch.assert_called_once_with(query)
            handler.send_json.assert_called_once_with(200,{'state':'missing'})
        for path in ('/api/transfers?q=one&q=two','/api/transfers?extra=one'):
            handler = self.handler(path); handler.do_GET()
            self.assertEqual(handler.send_json.call_args.args[0],400)
            self.assertEqual(handler.server.app.mock_calls,[])

    def test_state_price_route_only_reads_one_optional_filter(self):
        for path,query in [('/api/state-prices',''),('/api/state-prices?q=',''),('/api/state-prices?q=00012345','00012345')]:
            handler=self.handler(path)
            handler.server.app.state_prices.return_value={'state':'missing'}
            handler.do_GET()
            handler.server.app.state_prices.assert_called_once_with(query)
            handler.send_json.assert_called_once_with(200,{'state':'missing'})
        for path in ('/api/state-prices?q=one&q=two','/api/state-prices?input=outside.xml'):
            handler=self.handler(path);handler.do_GET()
            self.assertEqual(handler.send_json.call_args.args[0],400)
            self.assertEqual(handler.server.app.mock_calls,[])

    def test_intake_status_is_read_only_and_remote_downloading_is_separate(self):
        handler=self.handler('/api/state-price-intake');handler.do_GET()
        handler.send_json.assert_called_once_with(200,{'enabled':False,'remote_downloads':False})
        self.assertEqual(handler.server.app.mock_calls,[])
        handler=self.handler('/api/state-price-intake')
        handler.server.price_updates=SimpleNamespace(status={'enabled':True,'state':'partial','remote_downloads':False})
        handler.do_GET()
        handler.send_json.assert_called_once_with(200,handler.server.price_updates.status)
        self.assertEqual(handler.server.app.mock_calls,[])


if __name__ == '__main__':
    unittest.main()
