"""Bounded owner-free map browsing and failure states with invented polygons."""
import copy
import tempfile
import unittest
from pathlib import Path
from urllib.parse import parse_qs,urlsplit
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from property_map import browse_parcels,map_bounds,map_context

class PropertyMapTests(unittest.TestCase):
    def feature(self):
        return {'type':'Feature','properties':{'TAXKEY':'0012345678','OBJECTID':1,'OWNER':'never expose'},
                'geometry':{'type':'Polygon','coordinates':[[[-87.962,43.046],[-87.9615,43.046],[-87.9615,43.0465],[-87.962,43.0465],[-87.962,43.046]]]}}
    def test_projection_and_queries_keep_only_public_map_fields(self):
        feature=self.feature(); before=copy.deepcopy(feature); calls=[]
        def fetch(url):
            calls.append(parse_qs(urlsplit(url).query))
            return {'count':1} if 'returnCountOnly' in calls[-1] else {'type':'FeatureCollection','features':[feature]}
        result=browse_parcels([-87.963,43.045,-87.961,43.047],fetch)
        self.assertEqual(result['count'],1); self.assertEqual(feature,before)
        self.assertNotIn('OWNER',str(result));self.assertEqual(calls[1]['outFields'],['TAXKEY,OBJECTID,GIS_DATETIME'])
        self.assertEqual(result['collection']['features'][0]['properties']['taxkey'],'0012345678')
    def test_invalid_or_large_envelopes_do_not_fetch(self):
        def forbidden(url):raise AssertionError('Unexpected query')
        for bounds in ([True,43,-87.9,43.1],['nan',43,-87.9,43.1],[-90,43,-87.9,43.1],[1,2],[-87.9,43,-88,43.1]):
            with self.assertRaises(ValueError):browse_parcels(bounds,forbidden)
        self.assertEqual(browse_parcels([-88,43,-87.9,43.1],forbidden)['state'],'zoom')
    def test_dense_views_do_not_download_or_truncate_shapes(self):
        calls=[]
        def fetch(url):calls.append(url);return {'count':501}
        result=browse_parcels([-87.963,43.045,-87.961,43.047],fetch)
        self.assertEqual(result['state'],'zoom');self.assertEqual(len(calls),1)
        empty=browse_parcels([-87.963,43.045,-87.961,43.047],lambda url:{'count':0} if 'returnCountOnly' in url else {'type':'FeatureCollection','features':[]})
        self.assertEqual(empty['count'],0);self.assertIn('does not establish',empty['message'])
    def test_partial_duplicate_and_mismatched_source_shapes_fail(self):
        for features,count in [([],1),([self.feature(),self.feature()],2),([self.feature()],2)]:
            def fetch(url):return {'count':count} if 'returnCountOnly' in url else {'type':'FeatureCollection','features':features}
            with self.assertRaises(ValueError):browse_parcels([-87.963,43.045,-87.961,43.047],fetch)
        feature=self.feature();feature['properties']['TAXKEY']='untrusted'
        with self.assertRaises(ValueError):browse_parcels([-87.963,43.045,-87.961,43.047],lambda url:{'count':1} if 'returnCountOnly' in url else {'type':'FeatureCollection','features':[feature]})
        feature=self.feature();feature['properties']='not an object'
        with self.assertRaisesRegex(ValueError,'properties'):browse_parcels([-87.963,43.045,-87.961,43.047],lambda url:{'count':1} if 'returnCountOnly' in url else {'type':'FeatureCollection','features':[feature]})
    def test_missing_context_is_labeled_without_downloads(self):
        with tempfile.TemporaryDirectory() as directory:
            result=map_context(Path(directory),Path(directory))
        self.assertIsNone(result['history']);self.assertIsNone(result['lending']);self.assertEqual(len(result['limits']),2)
    def test_source_envelope_candidates_are_reconciled_before_exact_filtering(self):
        outside=self.feature();outside['properties']['OBJECTID']=2
        outside['geometry']['coordinates']=[[[x+.01,y] for x,y in ring] for ring in outside['geometry']['coordinates']]
        result=browse_parcels([-87.963,43.045,-87.961,43.047],lambda url:{'count':2} if 'returnCountOnly' in url else {'type':'FeatureCollection','features':[self.feature(),outside]})
        self.assertEqual((result['source_count'],result['count'],result['outside_view_count']),(2,1,1))
        outside['properties']['OBJECTID']=1
        with self.assertRaises(ValueError):browse_parcels([-87.963,43.045,-87.961,43.047],lambda url:{'count':2} if 'returnCountOnly' in url else {'type':'FeatureCollection','features':[self.feature(),outside]})

class PropertyMapBrowserTests(unittest.TestCase):
    @unittest.skipUnless(__import__('shutil').which('node'),'Node is optional for selected-property checks')
    def test_browser_keeps_subject_label_geometry_and_location_states_together(self):
        import subprocess
        result=subprocess.run(['node',str(Path(__file__).with_name('check_map_selection.cjs'))],capture_output=True,text=True,check=True)
        self.assertIn('map selection checks passed',result.stdout)

    @unittest.skipUnless(__import__('shutil').which('node'),'Node is optional for map response-order checks')
    def test_browser_preserves_latest_view_selection_and_zero_facts(self):
        import subprocess
        result=subprocess.run(['node',str(Path(__file__).with_name('check_property_map.cjs'))],capture_output=True,text=True,check=True)
        self.assertIn('property map checks passed',result.stdout)

    @unittest.skipUnless(__import__('shutil').which('node'),'Node is optional for parcel rendering checks')
    def test_browser_keeps_unchanged_layers_and_reuses_covered_views(self):
        import subprocess
        result=subprocess.run(['node',str(Path(__file__).with_name('check_parcel_render.cjs'))],capture_output=True,text=True,check=True)
        self.assertIn('parcel render checks passed',result.stdout)
