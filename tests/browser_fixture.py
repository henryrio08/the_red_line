"""Invented checked sources and a real local app, with publisher acquisition disabled."""
import copy
from contextlib import contextmanager
from pathlib import Path
from threading import Thread
from types import SimpleNamespace
from unittest.mock import patch

from download_properties import download
from local_app import LocalApp
from parcel_cache import ParcelViewCache
from serve import AppHandler, AppServer
from test_comparison_homes import home, sale
from test_evidence_packet import SUBJECT, OTHER, THIRD
from test_property_download import FakeAPI
from test_property_map import PropertyMapTests
from test_sales_periods import SalesAPI


def prepared_app(root):
    app=LocalApp(root/'reports',root/'snapshots',root/'history',root/'rates',root/'missing.csv',root/'local-rates')
    keys=(SUBJECT,OTHER,THIRD)
    properties=FakeAPI();properties.rows=[{**home(key),'_id':i} for i,key in enumerate(keys,1)]
    download('mprop',app.snapshots,fetch=properties,page_size=2)
    sales=SalesAPI(2026);sales.rows=[]
    for i,key in enumerate(keys[1:],1):
        row=sale(key,str(i),Sale_date='01/02/2026',SoldasVacantFlag='0')
        row.pop('SoldAsVacantLand');row['_id']=i;sales.rows.append(row)
    download('sales_2026',app.snapshots,fetch=sales,page_size=2)
    features=[]
    for i,key in enumerate(keys):
        feature=copy.deepcopy(PropertyMapTests().feature())
        feature['properties']={'TAXKEY':key,'OBJECTID':i+1}
        for ring in feature['geometry']['coordinates']:
            for point in ring:point[0]+=i*.0005
        features.append(feature)
    def fetch(url):
        return {'count':len(features)} if 'returnCountOnly' in url else {'type':'FeatureCollection','features':copy.deepcopy(features)}
    app.parcel_views=ParcelViewCache(app.output/'parcel_views',fetch=fetch)
    app.map_layers=lambda:{'history':None,'lending':None,'limits':['Invented browser-test context only.']}
    original=app.map_property
    def geometry(key, unused):
        feature=next(feature for feature in features if feature['properties']['TAXKEY']==key)
        return {'type':'FeatureCollection','features':[copy.deepcopy(feature)]},{'test_only':True}
    def selected(payload):
        with patch('local_app.download_parcel',side_effect=geometry):return original(payload)
    app.map_property=selected
    def disabled(*args,**kwargs):raise ValueError('Publisher acquisition is disabled in the invented browser fixture')
    app.refresh=disabled;app.refresh_rates=disabled;app.prepare_context=disabled;app.build_historical_rates=disabled
    return app


@contextmanager
def running_fixture(root):
    app=prepared_app(Path(root))
    class QuietHandler(AppHandler):
        def log_message(self,*args):pass
    with AppServer(0,app) as server:
        server.RequestHandlerClass=QuietHandler
        thread=Thread(target=server.serve_forever,kwargs={'poll_interval':.01},daemon=True);thread.start()
        try:yield SimpleNamespace(app=app,origin=f'http://127.0.0.1:{server.server_address[1]}')
        finally:
            server.shutdown();thread.join(timeout=5)
            if thread.is_alive():raise RuntimeError('Invented browser fixture did not stop')
