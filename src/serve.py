"""Run The Red Line's private local browser app on the loopback interface."""

import argparse
import json
import mimetypes
import socket
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Lock, Thread
from urllib.parse import parse_qs, unquote, urlsplit

from hmda import PROJECT_ROOT
from local_app import LocalApp
from update_worker import UpdateWorker
from watch_retr import StatePriceWorker


class AppServer(ThreadingHTTPServer):
    """Serialize local builds and carry the service shared by request handlers."""

    allow_reuse_port = False

    def __init__(self, port, app):
        self.app = app
        self.build_lock = Lock()
        self.updates = None
        self.price_updates = None
        super().__init__(('127.0.0.1', port), AppHandler)

    def server_bind(self):
        """Keep a Windows app instance exclusive to its chosen loopback port."""
        if sys.platform == 'win32':
            self.allow_reuse_address = False
            self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        super().server_bind()


class AppHandler(BaseHTTPRequestHandler):
    """Expose a small same-origin API and only explicitly allowed static files."""

    server_version = 'TheRedLine/1'

    def allowed_host(self):
        port = self.server.server_address[1]
        return self.headers.get('Host') in {f'127.0.0.1:{port}', f'localhost:{port}'}

    def send_bytes(self, status, raw, content_type, attachment=None, frameable=False):
        self.send_response(status)
        self.send_header('Content-Type', content_type)
        self.send_header('Content-Length', str(len(raw)))
        self.send_header('Cache-Control', 'no-store')
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.send_header('Referrer-Policy', 'no-referrer')
        self.send_header('X-Frame-Options', 'SAMEORIGIN' if frameable else 'DENY')
        if attachment:
            self.send_header('Content-Disposition', f'attachment; filename="{attachment}"')
        self.end_headers()
        self.wfile.write(raw)

    def send_json(self, status, value):
        self.send_bytes(status, (json.dumps(value, allow_nan=False)+'\n').encode('utf-8'),
                        'application/json; charset=utf-8')

    def do_GET(self):
        if not self.allowed_host():
            self.send_json(403, {'error':'Use this app through its localhost address.'})
            return
        parsed = urlsplit(self.path)
        route = parsed.path
        try:
            if route == '/api/status':
                data = self.server.app.data_status()
                worker = getattr(self.server, 'updates', None)
                self.send_json(200, {**data, 'automatic_updates':worker.status if worker else {'enabled':False}})
            elif route == '/api/reports':
                self.send_json(200, self.server.app.library())
            elif route == '/api/map/labels':
                query = parse_qs(parsed.query,keep_blank_values=True)
                if set(query) != {'taxkeys'} or len(query['taxkeys']) != 1:
                    raise ValueError('Use one parcel label batch')
                self.send_json(200,self.server.app.map_labels(query['taxkeys'][0].split(',')))
            elif route == '/api/map/layers':
                self.send_json(200, self.server.app.map_layers())
            elif route in {'/api/map/view','/api/map/report'}:
                query = parse_qs(parsed.query, keep_blank_values=True)
                if route.endswith('/view'):
                    if (set(query) not in ({'bbox'}, {'bbox','refresh'}) or len(query['bbox']) != 1
                            or ('refresh' in query and query['refresh'] != ['1'])):
                        raise ValueError('Use one parcel view and an optional refresh=1')
                    bounds = query['bbox'][0].split(',')
                    value = self.server.app.map_view(bounds, refresh=True) if 'refresh' in query else self.server.app.map_view(bounds)
                else:
                    if set(query) != {'report'} or len(query['report']) != 1: raise ValueError('Use one map query')
                    value = self.server.app.map_report(query['report'][0])
                self.send_json(200, value)
            elif route == '/api/transfers':
                query = parse_qs(parsed.query, keep_blank_values=True)
                if set(query) - {'q'} or ('q' in query and len(query['q']) != 1):
                    raise ValueError('Enter one transfer address or parcel search')
                self.send_json(200, self.server.app.transfer_watch(query.get('q', [''])[0]))
            elif route == '/api/state-prices':
                query = parse_qs(parsed.query,keep_blank_values=True)
                if set(query) - {'q'} or ('q' in query and len(query['q']) != 1):
                    raise ValueError('Enter one state-price document, address or parcel filter')
                self.send_json(200,self.server.app.state_prices(query.get('q',[''])[0]))
            elif route == '/api/state-price-intake':
                worker = getattr(self.server,'price_updates',None)
                self.send_json(200,worker.status if worker else {'enabled':False,'remote_downloads':False})
            elif route == '/api/search':
                query = parse_qs(parsed.query)
                if set(query) != {'q'} or len(query['q']) != 1:
                    raise ValueError('Enter one address search')
                self.send_json(200, self.server.app.search(query['q'][0]))
            elif route in {'/', '/assets/app.js', '/assets/app.css','/assets/property_map.js','/assets/property_picker.js','/assets/leaflet.js','/assets/leaflet.css'}:
                name = {'/':'app.html', '/assets/app.js':'app.js', '/assets/app.css':'app.css',
                        '/assets/property_map.js':'property_map.js','/assets/property_picker.js':'property_picker.js','/assets/leaflet.js':'vendor/leaflet.js','/assets/leaflet.css':'vendor/leaflet.css'}[route]
                path = PROJECT_ROOT/'templates'/name
                content_type = 'text/html; charset=utf-8' if name.endswith('.html') else 'text/javascript; charset=utf-8' if name.endswith('.js') else 'text/css; charset=utf-8'
                self.send_bytes(200, path.read_bytes(), content_type)
            elif route.startswith('/files/'):
                path = self.server.app.file_path(unquote(route.removeprefix('/files/')))
                content_type = mimetypes.guess_type(path.name)[0] or 'application/octet-stream'
                self.send_bytes(200, path.read_bytes(), content_type, path.name if path.suffix == '.zip' else None,
                                frameable=path.suffix == '.html')
            else:
                self.send_json(404, {'error':'Page not found.'})
        except FileNotFoundError:
            self.send_json(400, {'error':'Local data is missing. Download the property and selected sales snapshots first.'})
        except (ValueError, OSError, KeyError) as error:
            self.send_json(400, {'error':str(error)})

    def do_POST(self):
        self.close_connection = True
        origin = self.headers.get('Origin')
        if (not self.allowed_host() or origin != 'http://' + self.headers.get('Host', '')
                or self.headers.get('Sec-Fetch-Site') not in {None, 'same-origin'}):
            self.send_json(403, {'error':'Open this app directly on localhost before making changes.'})
            return
        try:
            if self.headers.get('Transfer-Encoding') is not None:
                raise ValueError('Use a bounded JSON request')
            if self.headers.get('Content-Type', '').split(';')[0].strip() != 'application/json':
                raise ValueError('Send a JSON request')
            length = self.headers.get('Content-Length', '')
            if not length.isdecimal() or not 0 < int(length) <= 3 * 1024 * 1024:
                self.send_json(413, {'error':'Request is empty or too large; notes must be at most 2 MiB.'})
                return
            raw = self.rfile.read(int(length))
            if len(raw) != int(length):
                raise ValueError('The request was incomplete')
            payload = json.loads(raw)
            if not isinstance(payload, dict):
                raise ValueError('Send one JSON object')
            routes = {'/api/reports':self.server.app.create_report, '/api/editors':self.server.app.create_editor,
                      '/api/map/property':self.server.app.map_property,
                      '/api/packets':self.server.app.create_packet, '/api/refresh':self.server.app.refresh,
                      '/api/rates/refresh':self.server.app.refresh_rates, '/api/context':self.server.app.prepare_context,
                      '/api/rates/historical':self.server.app.build_historical_rates}
            action = routes.get(self.path)
            if action is None:
                self.send_json(404, {'error':'Action not found.'})
                return
            with self.server.build_lock:
                result = action(payload)
            self.send_json(201, result)
        except FileNotFoundError:
            self.send_json(400, {'error':'Local data is missing. Download the property and selected sales snapshots first.'})
        except (ValueError, OSError, KeyError, TypeError) as error:
            self.send_json(400, {'error':str(error)})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--port', type=int, default=8767, help='Local port; default 8767')
    parser.add_argument('--reports-dir', type=Path)
    parser.add_argument('--snapshot-dir', type=Path)
    parser.add_argument('--history-dir', type=Path)
    parser.add_argument('--rates-dir', type=Path)
    parser.add_argument('--hmda-file', type=Path)
    parser.add_argument('--local-rates-dir', type=Path)
    parser.add_argument('--retr-dir', type=Path, help='Selected manually imported public RETR prices')
    parser.add_argument('--state-price-inbox',type=Path,help='Opt in to automatic intake of completed local public RETR XML downloads')
    parser.add_argument('--state-price-check-seconds',type=int,default=15,help='Local inbox check interval, 5–300 seconds')
    parser.add_argument('--check-updates-hours', type=int, default=0,
                        help='Opt in to publisher checks every 1–168 hours while running; 0 disables them')
    args = parser.parse_args()
    if not 1 <= args.port <= 65535:
        parser.error('Use a port between 1 and 65535')
    if not 0 <= args.check_updates_hours <= 168:
        parser.error('Use 0 to disable automatic checks, or an interval of 1–168 hours')
    if not 5 <= args.state_price_check_seconds <= 300:
        parser.error('Use 5–300 seconds for state-price inbox checks')
    options = {name:getattr(args, name) for name in ('reports_dir','snapshot_dir','history_dir','rates_dir','hmda_file','local_rates_dir','retr_dir')
               if getattr(args, name) is not None}
    try:
        with AppServer(args.port, LocalApp(**options)) as server:
            if args.state_price_inbox is not None:
                server.price_updates = StatePriceWorker(server.app.retr,args.state_price_inbox,server.build_lock,args.state_price_check_seconds)
                Thread(target=server.price_updates.run,daemon=True,name='state-price-intake').start()
            if args.check_updates_hours:
                server.updates = UpdateWorker(server.app, server.build_lock, args.check_updates_hours)
                Thread(target=server.updates.run, daemon=True, name='publisher-checks').start()
            print(f'The Red Line: http://127.0.0.1:{args.port}\nKeep this terminal open. Press Ctrl+C to stop.', flush=True)
            try:
                server.serve_forever()
            finally:
                if server.updates: server.updates.stop.set()
                if server.price_updates: server.price_updates.stop.set()
    except KeyboardInterrupt:
        print('\nLocal app stopped.')
    except OSError as error:
        parser.exit(1, f'Could not start the local app: {error}\n')


if __name__ == '__main__':
    main()
