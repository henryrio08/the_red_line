"""Isolated browser preview with invented evidence and a controllable city-source double.

Run from the repository: python tests/preview_parcel_cache.py
The printed state file accepts mode ok/fail/empty, delay_seconds 0–8 and a clock
shift offset_seconds. No external requests or real report files are used.
"""
import argparse
import copy
import csv
import json
import shutil
import sys
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from serve import AppServer, AppHandler
from local_app import LocalApp
from parcel_cache import ParcelViewCache
from test_evidence_packet import fixture_report, SUBJECT
from evidence_packet import read_report
from test_property_map import PropertyMapTests
from test_property_lookup import property_row, write_csv
from property_sources import PROPERTY_FIELDS
from property_lookup import find_property, search_properties
from hmda import file_sha256


def preview(port, state_file):
    state_file.write_text(json.dumps({'mode':'ok','delay_seconds':2,'offset_seconds':0}))
    calls_file=state_file.with_suffix('.calls.jsonl');calls_file.write_text('')
    def settings(): return json.loads(state_file.read_text(encoding='utf-8-sig'))
    def clock(): return time.time()+float(settings()['offset_seconds'])
    feature=PropertyMapTests().feature()
    features=[]
    def fetch(url):
        state=settings()
        with calls_file.open('a',encoding='utf-8') as log:log.write(json.dumps({'url':url,'mode':state['mode']})+'\n')
        time.sleep(max(0,min(8,float(state['delay_seconds']))))
        if state['mode']=='fail':raise TimeoutError('Invented city timeout for isolated browser testing')
        if 'returnCountOnly' in url:return {'count':0 if state['mode']=='empty' else len(features)}
        return {'type':'FeatureCollection','features':[] if state['mode']=='empty' else features}
    class PreviewHandler(AppHandler):
        def send_bytes(self,status,raw,content_type,attachment=None,frameable=False):
            if content_type.startswith('text/html'):
                banner=b'<div style="position:fixed;top:0;left:0;right:0;z-index:99999;background:#ffe8a5;color:#222;font:12px/18px sans-serif;text-align:center;pointer-events:none">TEST ONLY: invented parcels and evidence; no city requests</div>'
                raw=raw.replace(b'</body>',banner+b'</body>')
            super().send_bytes(status,raw,content_type,attachment=attachment,frameable=frameable)
    with tempfile.TemporaryDirectory(prefix='red-line-parcel-browser-') as directory:
        root=Path(directory); fixture=root/'fixture';fixture.mkdir()
        report_path=fixture_report(fixture);report,_=read_report(report_path)
        app=LocalApp(reports_dir=root/'web',snapshot_dir=root/'snapshots',history_dir=root/'history',rates_dir=root/'rates',hmda_file=root/'missing.csv',local_rates_dir=root/'local-rates')
        destination=app.output/'reports'/'fixture';destination.mkdir(parents=True)
        for path in (report_path,report_path.with_suffix('.html')):shutil.copyfile(path,destination/path.name)
        with (fixture/'properties.csv').open(encoding='utf-8',newline='') as stream:rows=list(csv.DictReader(stream))
        for i in range(3,12):
            row=property_row(str(9000000000+i));row.update(HOUSE_NR_LO=str(104+i*2),HOUSE_NR_HI='');rows.append(row)
        labels_path=root/'labels.csv';write_csv(labels_path,PROPERTY_FIELDS,rows)
        for i,row in enumerate(rows):
            shape=copy.deepcopy(feature);shape['properties'].update(TAXKEY=row['TAXKEY'],OBJECTID=i+1)
            dx,dy=(i%4-1)*.0005,(i//4-1)*.0004
            shape['geometry']['coordinates']=[[[x+dx,y+dy] for x,y in ring] for ring in shape['geometry']['coordinates']]
            features.append(shape)
        label_metadata={'csv_sha256':file_sha256(labels_path),'snapshot_id':'invented-label-snapshot',
                        'source_modified':'invented test snapshot','retrieved_at_utc':datetime.now(timezone.utc).isoformat()}
        app.map_labels=lambda keys:{**label_metadata,'properties':app.property_labels.labels(labels_path,label_metadata,keys)}
        def search(query):
            matches,total=search_properties(labels_path,query,limit=20)
            return {'matches':matches,'total':total,'retrieved_at_utc':label_metadata['retrieved_at_utc']}
        app.search=search
        app.parcel_views=ParcelViewCache(app.output/'parcel_views',fetch=fetch,clock=clock)
        app.map_layers=lambda:{'history':None,'lending':None,'limits':['Context is disabled in the isolated test preview.']}
        def disabled(*args,**kwargs):raise ValueError('Source acquisition is disabled in the isolated TEST ONLY preview')
        app.refresh=disabled;app.refresh_rates=disabled;app.prepare_context=disabled
        def selected_property(payload):
            if set(payload) != {'taxkey'}:raise ValueError('Select one invented test parcel')
            key=payload['taxkey'];row=find_property(labels_path,key)
            shape=next(shape for shape in features if shape['properties']['TAXKEY']==key)
            return {'taxkey':key,'address':'INVENTED TEST PROPERTY '+key,'property':row,
                    'history':report['neighborhood_history'],'source_modified':'invented test fixture',
                    'retrieved_at_utc':datetime.now(timezone.utc).isoformat(),
                    'geometry':{'type':'FeatureCollection','features':[{**shape,'properties':{'taxkey':key}}]}}
        app.map_property=selected_property
        with AppServer(port,app) as server:
            server.RequestHandlerClass=PreviewHandler
            print(f'Isolated test preview: http://127.0.0.1:{port}\nState file: {state_file}\nInvented source calls: {calls_file}\nTemporary data: {root}',flush=True)
            try:server.serve_forever()
            except KeyboardInterrupt:pass


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--port',type=int,default=8769)
    parser.add_argument('--state-file',type=Path,default=Path(tempfile.gettempdir())/'red-line-parcel-preview-state.json')
    args=parser.parse_args()
    preview(args.port,args.state_file)
