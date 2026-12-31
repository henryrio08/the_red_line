"""Bounded browsing cache and one background city request, separate from evidence."""

import copy
import hashlib
import json
import math
import os
import re
import ssl
import tempfile
import time
from collections import OrderedDict
from datetime import datetime, timezone
from http.client import HTTPException
from pathlib import Path
from threading import Lock, Thread
from urllib.request import Request, urlopen

import certifi

from history_sources import PARCEL_LAYER, collection_features, polygon_geometry
from property_map import browse_parcels, map_bounds
from property_sources import normalize_taxkey

MAX_BYTES = 4 * 1024 * 1024
MAX_VIEWS = 12
FRESH_SECONDS = 15 * 60
MAX_AGE_SECONDS = 7 * 24 * 60 * 60


def json_bytes(value):
    """Use one deterministic, finite JSON encoding for storage identity and size."""
    return json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False).encode('utf-8')


def view_key(bounds):
    """Keep validated coordinates out of filenames; identical views share a key."""
    return hashlib.sha256(json_bytes(list(bounds))).hexdigest()


def contains_bounds(outer, inner):
    """Reuse only one envelope that contains the whole requested viewport, never a union."""
    return outer[0] <= inner[0] and outer[1] <= inner[1] and outer[2] >= inner[2] and outer[3] >= inner[3]


def buffered_bounds(values):
    """Prepare a modest 20% cushion per side, within the same city/size limits."""
    west, south, east, north = map_bounds(values)
    dx, dy = (east-west)*.2, (north-south)*.2
    padded = (max(-88.3,west-dx), max(42.75,south-dy), min(-87.6,east+dx), min(43.3,north+dy))
    return padded if padded[2]-padded[0] <= .04 and padded[3]-padded[1] <= .04 else (west,south,east,north)


def request_parcel_json(url):
    """Bound public browsing reads and socket waits without changing evidence downloads."""
    request = Request(url, headers={'User-Agent':'TheRedLine/0.1 educational research', 'Accept':'application/json'})
    try:
        with urlopen(request, context=ssl.create_default_context(cafile=certifi.where()), timeout=6) as response:
            raw = response.read(MAX_BYTES + 1)
    except HTTPException as error:
        raise OSError('The city parcel connection ended before its response was complete') from error
    if len(raw) > MAX_BYTES:
        raise ValueError('This parcel view is too detailed; zoom closer')
    value = json.loads(raw)
    if not isinstance(value, dict) or 'error' in value:
        raise ValueError('The city parcel service returned an error or unexpected JSON')
    return value


def validate_saved_view(result, bounds, now):
    """Recheck exact source, date, counts, allowed fields and geometry before reuse."""
    allowed = {'state','collection','count','source_count','outside_view_count','source_url','checked_at_utc','message'}
    if not isinstance(result, dict) or set(result) != allowed or result['state'] != 'ready' or result['source_url'] != PARCEL_LAYER:
        raise ValueError('Invalid saved parcel view contract')
    checked = datetime.fromisoformat(result['checked_at_utc'])
    if checked.tzinfo is None or not math.isfinite(checked.timestamp()) or not -60 <= now-checked.timestamp() <= MAX_AGE_SECONDS:
        raise ValueError('Saved parcel view is expired or has an invalid date')
    count, source, outside = (result[key] for key in ('count','source_count','outside_view_count'))
    if any(type(n) is not int or n < 0 for n in (count, source, outside)) or not 0 < count <= source <= 500 or count+outside != source:
        raise ValueError('Saved parcel counts do not reconcile')
    collection = result['collection']
    if not isinstance(collection, dict) or set(collection) != {'type','features'}:
        raise ValueError('Unexpected saved collection fields')
    features = collection_features(collection)
    if len(features) != count:
        raise ValueError('Saved parcel shapes do not match their count')
    from shapely.geometry import box
    envelope = box(*bounds)
    seen = set()
    for feature in features:
        if set(feature) != {'type','geometry','properties'} or not isinstance(feature.get('geometry'),dict) or set(feature['geometry']) != {'type','coordinates'}:
            raise ValueError('Unexpected saved feature fields')
        p = feature.get('properties')
        if not isinstance(p, dict) or set(p) != {'taxkey','object_id','source_geometry_date'}:
            raise ValueError('Unexpected saved parcel fields')
        if normalize_taxkey(p['taxkey']) != p['taxkey']:
            raise ValueError('Saved parcel keys must retain their canonical text form')
        date = p['source_geometry_date']
        if date is not None and (type(date) not in (int, float) or not math.isfinite(date)):
            raise ValueError('Invalid saved source geometry date')
        identity = p['object_id']
        if type(identity) is not int or identity in seen or not polygon_geometry(feature.get('geometry')).intersects(envelope):
            raise ValueError('Invalid, duplicate or misplaced saved parcel shape')
        seen.add(identity)
    if len(json_bytes(result)) > MAX_BYTES:
        raise ValueError('Saved parcel view exceeds its size limit')
    return result


def launch_refresh(target):
    """One daemon worker cannot keep the local app alive after shutdown."""
    Thread(target=target, name='parcel-view-refresh', daemon=True).start()


class ParcelViewCache:
    """Serve checked local views immediately and never queue obsolete city requests."""

    def __init__(self, root, fetch=request_parcel_json, clock=time.time, launch=launch_refresh):
        self.root = Path(root)
        self.fetch, self.clock, self.launch = fetch, clock, launch
        self.lock = Lock()
        self.memory = OrderedDict()
        self.outcomes = OrderedDict()
        self.active = None
        self.retry_at = 0
        self.failures = 0
        self.error = None
        self.failed_key = None
        self.storage_note = None

    def _read(self, key, bounds):
        """Ignore broken/expired cache entries; do not make source failure hide evidence."""
        if key in self.memory:
            stored_bounds, result = self.memory[key]
            if tuple(bounds) != tuple(stored_bounds): return None
            checked = datetime.fromisoformat(result['checked_at_utc']).timestamp()
            if -60 <= self.clock()-checked <= MAX_AGE_SECONDS:
                self.memory.move_to_end(key)
                return result
            del self.memory[key]
        path = self.root/(key+'.json')
        try:
            if path.is_symlink(): return None
            with path.open('rb') as stream: raw = stream.read(MAX_BYTES + 2049)
            if len(raw) > MAX_BYTES + 2048: return None
            saved = json.loads(raw)
            if set(saved) != {'format_version','bounds','result','sha256'} or saved['format_version'] != 1 or saved['bounds'] != list(bounds): return None
            payload = {name:saved[name] for name in ('format_version','bounds','result')}
            if hashlib.sha256(json_bytes(payload)).hexdigest() != saved['sha256']: return None
            result = validate_saved_view(saved['result'], bounds, self.clock())
            self.memory[key] = (tuple(bounds), result)
            while len(self.memory) > MAX_VIEWS: self.memory.popitem(last=False)
            return result
        except (OSError, ValueError, KeyError, TypeError, OverflowError):
            return None

    def _covering(self, bounds):
        """Find a checked enclosing window, preferring recent data and a small area."""
        candidates = {}
        for key, (envelope, result) in list(self.memory.items()):
            if contains_bounds(envelope, bounds): candidates[key] = (envelope, result['checked_at_utc'])
        try:
            paths = [p for p in self.root.glob('*.json') if re.fullmatch(r'[0-9a-f]{64}\.json',p.name) and not p.is_symlink()]
            paths = sorted(paths, key=lambda p:p.stat().st_mtime, reverse=True)[:MAX_VIEWS]
        except OSError: paths = []
        for path in paths:
            if path.stem in candidates: continue
            try:
                with path.open('rb') as stream: raw = stream.read(MAX_BYTES+2049)
                if len(raw) > MAX_BYTES+2048: continue
                value = json.loads(raw)
                envelope = map_bounds(value['bounds'])
                if view_key(envelope) != path.stem or not contains_bounds(envelope, bounds): continue
                candidates[path.stem] = (envelope, value['result']['checked_at_utc'])
            except (OSError, ValueError, KeyError, TypeError): continue
        ranked = []
        for key, (envelope, stamp) in candidates.items():
            try:
                age = self.clock()-datetime.fromisoformat(stamp).timestamp()
                ranked.append((age >= FRESH_SECONDS, (envelope[2]-envelope[0])*(envelope[3]-envelope[1]), key, envelope))
            except (ValueError, TypeError, OverflowError): continue
        for _, _, key, envelope in sorted(ranked):
            result = self._read(key, envelope)
            if result is not None: return tuple(envelope), result
        return None

    def _save(self, key, bounds, result):
        """Replace one complete cache entry atomically and prune only owned cache files."""
        self.root.mkdir(parents=True, exist_ok=True)
        payload = {'format_version':1,'bounds':list(bounds),'result':result}
        raw = json_bytes({**payload,'sha256':hashlib.sha256(json_bytes(payload)).hexdigest()})
        # Make room before writing, so a locked/unremovable file cannot grow the cache.
        paths = [p for p in self.root.glob('*.json') if re.fullmatch(r'[0-9a-f]{64}\.json',p.name) and not p.is_symlink() and p.stem != key]
        for path in sorted(paths, key=lambda p:p.stat().st_mtime, reverse=True)[MAX_VIEWS-1:]: path.unlink(missing_ok=True)
        temporary = None
        try:
            with tempfile.NamedTemporaryFile(dir=self.root, prefix='.parcel-', delete=False) as stream:
                temporary = Path(stream.name)
                stream.write(raw)
            os.replace(temporary, self.root/(key+'.json'))
        finally:
            if temporary is not None: temporary.unlink(missing_ok=True)

    def _reply(self, saved, state, message, refreshing=False, coverage_bounds=None, **extra):
        """Copy data before adding request state; cached evidence is never mutated."""
        result = copy.deepcopy(saved) if saved else {'collection':None}
        result.update({'state':state, 'message':message, 'refreshing':refreshing,
                       'cache_status':'saved' if saved else 'none', **extra})
        result['coverage_bounds'] = list(coverage_bounds) if saved and coverage_bounds else None
        result['data_version'] = hashlib.sha256(json_bytes(saved['collection'])).hexdigest() if saved else None
        if saved:
            result['age_seconds'] = max(0, int(self.clock()-datetime.fromisoformat(saved['checked_at_utc']).timestamp()))
        if self.storage_note: result['storage_note'] = self.storage_note
        return result

    def _run(self, key, bounds):
        """Publish only complete nonempty views; failures and empty responses keep old data."""
        try:
            source_bounds = buffered_bounds(bounds)
            result = browse_parcels(source_bounds, fetch=self.fetch)
            if result['state'] == 'zoom' and source_bounds != tuple(bounds):
                source_bounds = tuple(bounds)
                result = browse_parcels(source_bounds, fetch=self.fetch)
            source_key = view_key(source_bounds)
            if result['state'] == 'ready' and result['count']:
                result['checked_at_utc'] = datetime.fromtimestamp(self.clock(), timezone.utc).isoformat()
                validate_saved_view(result, source_bounds, self.clock())
                note = None
                try: self._save(source_key, source_bounds, result)
                except OSError: note = 'Outlines are available in this session, but could not be saved on this computer.'
                with self.lock:
                    self.memory[source_key] = (source_bounds, result)
                    self.memory.move_to_end(source_key)
                    while len(self.memory) > MAX_VIEWS: self.memory.popitem(last=False)
                    self.outcomes.pop(key, None)
                    self.error, self.failures, self.retry_at, self.storage_note = None, 0, 0, note
                    self.failed_key = None
            else:
                # Empty source responses must not erase an earlier checked nonempty view.
                with self.lock:
                    self.outcomes[key] = (result, self.clock()+30)
                    while len(self.outcomes) > MAX_VIEWS: self.outcomes.popitem(last=False)
        except (OSError, ValueError, KeyError, TypeError, OverflowError) as error:
            with self.lock:
                self.failures = min(self.failures+1, 3)
                self.retry_at = self.clock()+min(30 * 2**(self.failures-1), 120)
                self.error = str(error)
                self.failed_key = key
        finally:
            with self.lock: self.active = None

    def view(self, values, refresh=False):
        """Return immediately; one pending view is polled instead of blocking HTTP threads."""
        bounds = map_bounds(values)
        if type(refresh) is not bool: raise ValueError('Use a boolean parcel refresh choice')
        if bounds[2]-bounds[0] > .04 or bounds[3]-bounds[1] > .04:
            return browse_parcels(bounds)
        key = view_key(bounds)
        start = False
        with self.lock:
            now = self.clock()
            saved = self._read(key, bounds)
            source_bounds = bounds
            if saved is None or now-datetime.fromisoformat(saved['checked_at_utc']).timestamp() >= FRESH_SECONDS:
                covering = self._covering(bounds)
                if covering and (saved is None or datetime.fromisoformat(covering[1]['checked_at_utc']).timestamp() > datetime.fromisoformat(saved['checked_at_utc']).timestamp()):
                    source_bounds, saved = covering
            stamp = saved['checked_at_utc'] if saved else None
            outcome = self.outcomes.get(key)
            if outcome and outcome[1] > now:
                result = outcome[0]
                if result['state'] == 'zoom': return copy.deepcopy(result)
                message = ('The latest city response returned no matching shapes. ' +
                           (f'Keeping {saved["count"]} saved outlines checked {stamp}; they may be outdated. ' if saved else '')+
                           'This does not establish that no properties exist here. Try another view or retry shortly.')
                return self._reply(saved, 'cached' if saved else 'empty', message, coverage_bounds=source_bounds, retry_in_seconds=math.ceil(outcome[1]-now))
            if (saved and now-datetime.fromisoformat(stamp).timestamp() < FRESH_SECONDS and not refresh
                    and self.active != key and self.failed_key != key):
                return self._reply(saved, 'ready', f'{saved["count"]} saved parcel outlines around this view · checked {stamp}.', coverage_bounds=source_bounds, cache_status='recent')
            if now < self.retry_at:
                delay = math.ceil(self.retry_at-now)
                message = f'The city parcel service could not be checked. Retry in {delay} seconds. '
                message += f'Showing {saved["count"]} saved outlines checked {stamp}; they may be outdated.' if saved else 'No saved outlines for this exact view. Address search and evidence tools remain available.'
                return self._reply(saved, 'cached' if saved else 'error', message, coverage_bounds=source_bounds, retry_in_seconds=delay)
            if self.active is None:
                self.active = key
                start = True
            message = (f'Showing {saved["count"]} saved outlines checked {stamp} while the city is checked; they may be outdated.' if saved else
                       'Checking city parcel outlines in the background. You can keep using address search and evidence tools.')
            response = self._reply(saved, 'cached' if saved else 'loading', message, refreshing=True, coverage_bounds=source_bounds, poll_after_ms=1500)
        if start:
            try: self.launch(lambda:self._run(key, bounds))
            except RuntimeError:
                with self.lock: self.active = None
                raise ValueError('The parcel refresh worker could not start; try again')
        return response
