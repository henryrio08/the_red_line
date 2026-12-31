"""Deterministic clock/worker doubles: no public calls or real report changes."""
import copy
import hashlib
import json
import sys
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from parcel_cache import ParcelViewCache, FRESH_SECONDS, MAX_AGE_SECONDS, MAX_VIEWS, MAX_BYTES, json_bytes, view_key, validate_saved_view, request_parcel_json, buffered_bounds, contains_bounds
import test_property_map as map_fixtures

BOUNDS = [-87.963,43.045,-87.961,43.047]

class ParcelCacheTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(); self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.now = 1800000000.0; self.jobs = []; self.calls = []
        self.feature = map_fixtures.PropertyMapTests().feature()
        def fetch(url):
            self.calls.append(url)
            return {'count':1} if 'returnCountOnly' in url else {'type':'FeatureCollection','features':[copy.deepcopy(self.feature)]}
        self.fetch = fetch
        self.cache = self.make_cache()

    def make_cache(self):
        return ParcelViewCache(self.root, fetch=self.fetch, clock=lambda:self.now, launch=self.jobs.append)

    def fill(self, cache=None, bounds=BOUNDS):
        cache = cache or self.cache
        self.assertTrue(cache.view(bounds)['refreshing']); self.jobs.pop(0)()
        return cache.view(bounds)

    def test_background_duplicate_requests_and_revisits_do_not_repeat_source_work(self):
        first = self.cache.view(BOUNDS)
        self.assertEqual(first['state'],'loading'); self.assertIsNone(first['collection']); self.assertEqual(self.calls,[])
        for _ in range(20): self.assertTrue(self.cache.view(BOUNDS)['refreshing'])
        self.assertEqual(len(self.jobs),1)
        self.jobs.pop()(); result = self.cache.view(BOUNDS)
        self.assertEqual(len(self.calls),2); self.assertEqual(result['cache_status'],'recent')
        self.assertEqual(result['count'],1); self.assertNotIn('OWNER',str(result))
        result['collection']['features'].clear()
        self.assertEqual(self.cache.view(BOUNDS)['count'],1)
        self.assertEqual(len(self.cache.view(BOUNDS)['collection']['features']),1)

    def test_simultaneous_clients_share_the_single_worker(self):
        from concurrent.futures import ThreadPoolExecutor
        with ThreadPoolExecutor(max_workers=8) as clients:
            replies=list(clients.map(lambda _:self.cache.view(BOUNDS),range(32)))
        self.assertEqual(len(self.jobs),1);self.assertEqual(self.calls,[])
        self.assertTrue(all(reply['refreshing'] for reply in replies))

    def test_restart_restores_checked_outlines_without_a_city_request(self):
        first = self.fill(); restarted = self.make_cache()
        result = restarted.view(BOUNDS)
        self.assertEqual(result['collection'],first['collection']); self.assertEqual(self.jobs,[])
        self.assertEqual(len(self.calls),2)

    def test_stale_cache_is_immediate_and_failure_keeps_disk_then_backs_off(self):
        self.fill(); path = self.root/(view_key(buffered_bounds(BOUNDS))+'.json'); before = path.read_bytes()
        self.now += FRESH_SECONDS+1
        response = self.cache.view(BOUNDS)
        self.assertEqual(response['state'],'cached'); self.assertTrue(response['refreshing']); self.assertEqual(response['count'],1)
        self.cache.fetch = lambda url: (_ for _ in ()).throw(TimeoutError('invented slow city'))
        self.jobs.pop()()
        for _ in range(20):
            response=self.cache.view(BOUNDS,refresh=True)
            self.assertEqual(response['state'],'cached'); self.assertEqual(response['retry_in_seconds'],30)
        self.assertEqual(self.jobs,[]); self.assertEqual(path.read_bytes(),before)
        self.now+=30; self.cache.view(BOUNDS,refresh=True); self.jobs.pop()()
        self.assertEqual(self.cache.view(BOUNDS)['retry_in_seconds'],60)
        self.now+=60; self.cache.view(BOUNDS,refresh=True); self.jobs.pop()()
        self.assertEqual(self.cache.view(BOUNDS)['retry_in_seconds'],120)

    def test_one_active_view_does_not_queue_obsolete_pans(self):
        self.cache.view(BOUNDS)
        for step in range(10):
            self.cache.view([-87.963+step/100000,43.045,-87.961,43.047])
        self.assertEqual(len(self.jobs),1); self.assertEqual(self.calls,[])
        self.jobs.pop()()
        other=[-87.963,43.045,-87.9604,43.047]
        self.cache.view(other); self.assertEqual(len(self.jobs),1)

    def test_empty_refresh_does_not_erase_previous_nonempty_view(self):
        self.fill(); path=self.root/(view_key(buffered_bounds(BOUNDS))+'.json'); before=path.read_bytes()
        self.cache.fetch=lambda url: {'count':0} if 'returnCountOnly' in url else {'type':'FeatureCollection','features':[]}
        self.cache.view(BOUNDS,refresh=True); self.jobs.pop()()
        result=self.cache.view(BOUNDS)
        self.assertEqual(result['state'],'cached'); self.assertEqual(result['count'],1)
        self.assertIn('returned no matching shapes',result['message']); self.assertEqual(path.read_bytes(),before)
        self.assertEqual(len(self.jobs),0)

    def test_corrupt_expired_and_wrong_source_caches_are_not_displayed(self):
        self.fill(); path=self.root/(view_key(buffered_bounds(BOUNDS))+'.json'); original=path.read_bytes()
        path.write_bytes(b'{broken'); result=self.make_cache().view(BOUNDS)
        self.assertIsNone(result['collection']); self.jobs.pop()()
        path.write_bytes(original); self.now+=MAX_AGE_SECONDS+1
        self.assertIsNone(self.make_cache().view(BOUNDS)['collection']); self.jobs.clear()
        self.now-=MAX_AGE_SECONDS+1
        value=json.loads(original); value['result']['source_url']='https://untrusted.example'
        payload={k:value[k] for k in ('format_version','bounds','result')}; value['sha256']=hashlib.sha256(json_bytes(payload)).hexdigest()
        path.write_bytes(json_bytes(value))
        self.assertIsNone(self.make_cache().view(BOUNDS)['collection'])

    def test_cache_rejects_extra_fields_duplicates_missing_shapes_and_future_dates(self):
        result=self.fill()
        # The on-disk contract is deliberately narrower than a browser progress reply.
        saved=json.loads(next(self.root.glob('*.json')).read_bytes())['result']
        for mutate in [lambda r:r['collection']['features'][0]['properties'].update(OWNER='no'),
                       lambda r:r['collection']['features'].clear(),
                       lambda r:r.update(checked_at_utc=datetime.fromtimestamp(self.now+120,timezone.utc).isoformat()),
                       lambda r:r.update(count=True),
                       lambda r:r['collection'].update(crs={'properties':[]}),
                       lambda r:r['collection']['features'][0].update(OWNER='no'),
                       lambda r:r['collection']['features'][0]['geometry'].update(OWNER='no'),
                       lambda r:r['collection']['features'][0]['properties'].update(source_geometry_date={'OWNER':'no'})]:
            broken=copy.deepcopy(saved); mutate(broken)
            with self.assertRaises((ValueError,TypeError)): validate_saved_view(broken,BOUNDS,self.now)
        broken=copy.deepcopy(saved); broken['collection']['features']*=2;broken.update(count=2,source_count=2)
        with self.assertRaises(ValueError):validate_saved_view(broken,BOUNDS,self.now)

    def test_unwritable_cache_still_serves_checked_shapes_in_memory(self):
        self.cache.view(BOUNDS)
        with patch.object(self.cache,'_save',side_effect=PermissionError('invented disk failure')):self.jobs.pop()()
        result=self.cache.view(BOUNDS)
        self.assertEqual(result['count'],1);self.assertIn('could not be saved',result['storage_note'])

    def test_wide_and_invalid_views_never_start_work(self):
        self.assertEqual(self.cache.view([-88,43,-87.9,43.1])['state'],'zoom')
        with self.assertRaises(ValueError):self.cache.view([True,43,-87.9,43.1])
        with self.assertRaises(ValueError):self.cache.view(BOUNDS,refresh='yes')
        self.assertEqual(self.jobs,[])

    def test_browsing_transport_bounds_wait_size_and_source_errors(self):
        from unittest.mock import MagicMock
        response=MagicMock();response.__enter__.return_value=response
        with patch('parcel_cache.urlopen',return_value=response) as open_url:
            response.read.return_value=b'{"count":1}'
            self.assertEqual(request_parcel_json('https://example.org'),{'count':1})
            self.assertEqual(open_url.call_args.kwargs['timeout'],6)
            response.read.assert_called_with(MAX_BYTES+1)
            for raw in (b'{"error":{}}',b'[]',b'x'*(MAX_BYTES+1)):
                response.read.return_value=raw
                with self.assertRaises(ValueError):request_parcel_json('https://example.org')

            from http.client import IncompleteRead
            response.read.side_effect=IncompleteRead(b'partial',10)
            with self.assertRaisesRegex(OSError,'before its response was complete'):request_parcel_json('https://example.org')

    def test_pruning_only_removes_owned_cache_entries(self):
        result=self.fill(); saved=json.loads(next(self.root.glob('*.json')).read_bytes())['result']
        unrelated=self.root/'keep-me.json';unrelated.write_text('not a cache entry')
        for step in range(MAX_VIEWS+3):
            bounds=[-87.963-step/100000,43.045,-87.961,43.047]
            self.cache._save(view_key(bounds),bounds,saved)
        self.assertEqual(len([p for p in self.root.glob('*.json') if len(p.stem)==64]),MAX_VIEWS)
        self.assertEqual(unrelated.read_text(),'not a cache entry')

    def test_failed_pruning_cannot_grow_the_disk_cache(self):
        self.fill();saved=json.loads(next(self.root.glob('*.json')).read_bytes())['result']
        for step in range(MAX_VIEWS):
            bounds=[-87.963-step/100000,43.045,-87.961,43.047]
            self.cache._save(view_key(bounds),bounds,saved)
        before=set(self.root.glob('*.json'))
        with patch.object(Path,'unlink',side_effect=PermissionError('invented locked file')):
            with self.assertRaises(PermissionError):self.cache._save('a'*64,BOUNDS,saved)
        self.assertEqual(set(self.root.glob('*.json')),before)

    def test_forced_recent_view_keeps_progress_and_failure_visible_until_recovery(self):
        self.fill()
        response=self.cache.view(BOUNDS,refresh=True)
        self.assertEqual(response['state'],'cached');self.assertTrue(response['refreshing'])
        self.assertTrue(self.cache.view(BOUNDS)['refreshing']);self.assertEqual(len(self.jobs),1)
        self.cache.fetch=lambda url: (_ for _ in ()).throw(TimeoutError('invented forced refresh outage'))
        self.jobs.pop()()
        failed=self.cache.view(BOUNDS)
        self.assertEqual(failed['state'],'cached');self.assertFalse(failed['refreshing'])
        self.assertEqual(failed['retry_in_seconds'],30);self.assertEqual(failed['count'],1)
        self.now+=30;self.cache.fetch=self.fetch
        self.assertTrue(self.cache.view(BOUNDS)['refreshing']);self.jobs.pop()()
        self.assertEqual(self.cache.view(BOUNDS)['state'],'ready');self.assertIsNone(self.cache.failed_key)

    def test_small_pans_and_zoom_ins_reuse_one_checked_surrounding_window(self):
        first=self.fill();self.assertEqual(first['coverage_bounds'],list(buffered_bounds(BOUNDS)))
        for bounds in ([-87.9629,43.0451,-87.9609,43.0471],[-87.9625,43.0455,-87.9615,43.0465]):
            result=self.cache.view(bounds)
            self.assertEqual(result['state'],'ready');self.assertEqual(result['data_version'],first['data_version'])
            self.assertTrue(contains_bounds(result['coverage_bounds'],bounds))
        self.assertEqual(len(self.calls),2);self.assertEqual(self.jobs,[])
        restarted=self.make_cache();self.assertEqual(restarted.view([-87.9625,43.0455,-87.9615,43.0465])['state'],'ready')
        self.assertEqual(len(self.calls),2)

    def test_partial_overlap_cannot_claim_a_complete_saved_window(self):
        self.fill()
        result=self.cache.view([-87.962,43.045,-87.9604,43.047])
        self.assertIsNone(result['collection']);self.assertTrue(result['refreshing'])
        self.assertEqual(len(self.jobs),1)

    def test_dense_buffer_falls_back_to_the_requested_window_without_truncation(self):
        calls=[]
        def fetch(url):
            calls.append(url)
            if len(calls)==1:return {'count':501}
            return self.fetch(url)
        self.cache.fetch=fetch
        result=self.fill()
        self.assertEqual(len(calls),3);self.assertEqual(result['coverage_bounds'],BOUNDS)
        self.assertEqual(result['count'],1)

    def test_buffer_stays_inside_region_and_never_expands_a_wide_request(self):
        for bounds in (BOUNDS,[-88.3,42.75,-88.299,42.751],[-87.601,43.299,-87.6,43.3]):
            self.assertTrue(contains_bounds(buffered_bounds(bounds),bounds))
            from property_map import map_bounds
            self.assertEqual(tuple(map_bounds(buffered_bounds(bounds))),buffered_bounds(bounds))
        bounds=[-88.1,43,-88.065,43.035]
        self.assertEqual(buffered_bounds(bounds),tuple(bounds))

    def test_adjacent_saved_windows_are_not_merged_across_unchecked_gaps(self):
        from property_map import browse_parcels
        native=browse_parcels(BOUNDS,fetch=self.fetch)
        native['checked_at_utc']=datetime.fromtimestamp(self.now,timezone.utc).isoformat()
        for half in ([-87.963,43.045,-87.962,43.047],[-87.962,43.045,-87.961,43.047]):
            self.cache._save(view_key(half),half,native)
        response=self.cache.view(BOUNDS)
        self.assertIsNone(response['collection']);self.assertTrue(response['refreshing'])

    def test_geometry_version_changes_with_content_but_not_a_new_check_time(self):
        first=self.fill();self.now+=1
        self.cache.view(BOUNDS,refresh=True);self.jobs.pop()()
        second=self.cache.view(BOUNDS)
        self.assertNotEqual(second['checked_at_utc'],first['checked_at_utc'])
        self.assertEqual(second['data_version'],first['data_version'])
        ring=self.feature['geometry']['coordinates'][0]
        self.feature['geometry']['coordinates'][0]=[[x+.00001,y] for x,y in ring]
        self.now+=1;self.cache.view(BOUNDS,refresh=True);self.jobs.pop()()
        self.assertNotEqual(self.cache.view(BOUNDS)['data_version'],first['data_version'])

    def test_newer_enclosing_data_beats_a_stale_exact_window(self):
        current=self.fill()
        native=json.loads(next(self.root.glob('*.json')).read_bytes())['result']
        native['checked_at_utc']=datetime.fromtimestamp(self.now-FRESH_SECONDS-1,timezone.utc).isoformat()
        self.cache._save(view_key(BOUNDS),BOUNDS,native)
        result=self.cache.view(BOUNDS)
        self.assertEqual(result['checked_at_utc'],current['checked_at_utc'])
        self.assertEqual(result['coverage_bounds'],current['coverage_bounds']);self.assertEqual(self.jobs,[])

    def test_forced_check_inside_an_enclosing_window_still_reports_progress(self):
        self.fill();inner=[-87.9628,43.0452,-87.9612,43.0468]
        self.assertEqual(self.cache.view(inner)['state'],'ready')
        self.assertTrue(self.cache.view(inner,refresh=True)['refreshing'])
        self.assertTrue(self.cache.view(inner)['refreshing']);self.assertEqual(len(self.jobs),1)
        self.now+=1;self.jobs.pop()()
        self.assertEqual(self.cache.view(inner)['state'],'ready')

    def test_new_buffer_refresh_replaces_a_recent_legacy_exact_view(self):
        first=self.fill()
        native=json.loads(next(self.root.glob('*.json')).read_bytes())['result']
        self.cache._save(view_key(BOUNDS),BOUNDS,native)
        self.now+=1;self.cache.view(BOUNDS,refresh=True);self.jobs.pop()()
        result=self.cache.view(BOUNDS)
        self.assertNotEqual(result['checked_at_utc'],first['checked_at_utc'])
        self.assertEqual(result['coverage_bounds'],list(buffered_bounds(BOUNDS)))
        self.assertFalse(result['refreshing'])
