"""Bounded public parcel browsing, kept separate from frozen evidence builders."""

import math
from datetime import datetime, timezone
from urllib.parse import urlencode
from shapely.geometry import box

from build_map import validate_map_inputs
from history_sources import PARCEL_LAYER, collection_features, polygon_geometry, request_json, load_snapshot as load_geometry
from hmda import file_sha256
from property_sources import normalize_taxkey
import json


def map_bounds(values):
    """Accept one finite Milwaukee-area west/south/east/north envelope."""
    if not isinstance(values, (list, tuple)) or len(values) != 4:
        raise ValueError('Use one west,south,east,north map envelope')
    try:
        if any(isinstance(value, bool) for value in values): raise ValueError()
        west, south, east, north = [float(value) for value in values]
    except (TypeError, ValueError) as error:
        raise ValueError('Use finite map coordinates') from error
    if not all(math.isfinite(value) for value in (west,south,east,north)) or not (-88.3 <= west < east <= -87.6 and 42.75 <= south < north <= 43.3):
        raise ValueError('Explore a map window within the Milwaukee area')
    return west,south,east,north


def browse_parcels(values, fetch=request_json):
    """Check source count and complete owner-free polygons; never truncate silently."""
    bounds = map_bounds(values)
    west,south,east,north = bounds
    empty = {'type':'FeatureCollection','features':[]}
    if east-west > .04 or north-south > .04:
        return {'state':'zoom','collection':empty,'message':'Zoom in to a few blocks to load parcel outlines.'}
    query = {'where':'TAXKEY IS NOT NULL','geometry':','.join(str(v) for v in bounds),
             'geometryType':'esriGeometryEnvelope','inSR':4326,'spatialRel':'esriSpatialRelIntersects'}
    count_url = PARCEL_LAYER+'/query?'+urlencode({**query,'f':'json','returnCountOnly':'true'})
    count = fetch(count_url).get('count')
    if type(count) is not int or count < 0: raise ValueError('The city parcel count was not valid')
    if count > 500:
        return {'state':'zoom','collection':empty,'message':f'{count:,} parcel shapes intersect this view. Zoom closer to load at most 500.'}
    url = PARCEL_LAYER+'/query?'+urlencode({**query,'f':'geojson','outSR':4326,
        'outFields':'TAXKEY,OBJECTID,GIS_DATETIME','returnGeometry':'true'})
    source = fetch(url)
    features = collection_features(source)
    if len(features) != count: raise ValueError('Parcel shapes changed during loading; try this view again')
    clean, seen, outside = [], set(), 0
    for feature in features:
        p = feature.get('properties')
        if not isinstance(p, dict): raise ValueError('Expected parcel shape properties')
        key = normalize_taxkey(p.get('TAXKEY'))
        identity = p.get('OBJECTID')
        if type(identity) is not int or identity in seen: raise ValueError('Invalid or repeated parcel shape identifier')
        polygon = polygon_geometry(feature.get('geometry'))
        seen.add(identity)
        # ArcGIS can return envelope candidates outside the exact WGS84 window.
        # Validate the complete response first, then disclose our exact filtering.
        if not polygon.intersects(box(*bounds)):
            outside += 1
            continue
        clean.append({'type':'Feature','geometry':feature['geometry'],
                      'properties':{'taxkey':key,'object_id':identity,'source_geometry_date':p.get('GIS_DATETIME')}})
    return {'state':'ready','collection':{'type':'FeatureCollection','features':clean},'count':len(clean),
            'source_count':count,'outside_view_count':outside,
            'source_url':PARCEL_LAYER,'checked_at_utc':datetime.now(timezone.utc).isoformat(),
            'message':(f'{len(clean):,} parcel shapes in this view. Select an outline to read its property record.' if clean else
                       'No matching parcel shapes were returned for this view. This does not establish that no properties exist here. Try another view or address search.')}


def map_context(history_dir, processed_dir):
    """Read checked historical and lending layers without downloading or deriving new rates."""
    result = {'history':None,'lending':None,'limits':[]}
    try:
        collection, metadata = load_geometry('archive', history_dir)
        result['history'] = {'collection':{'type':'FeatureCollection','features':[
            {'type':'Feature','geometry':f['geometry'],'properties':{k:f['properties'].get(k) for k in ('label','grade','area_id')}}
            for f in collection['features']]},'map_year':metadata['map_year'], 'retrieved_at_utc':metadata['retrieved_at_utc'],
            'credit':'Mapping Inequality · Nelson, Winling et al. · University of Richmond DSL · CC BY-NC 2.5',
            'source_url':metadata['source_page']}
    except FileNotFoundError: result['limits'].append('Historical map is not prepared on this computer.')
    except (ValueError,OSError,KeyError): result['limits'].append('Historical map failed its saved-source checks.')
    try:
        path = processed_dir/'mapped_tracts_2024.geojson'
        audit = json.loads((processed_dir/'boundary_join_2024.json').read_text())
        if file_sha256(path) != audit['joined_geojson_sha256']: raise ValueError('Changed lending file')
        collection = json.loads(path.read_text()); validate_map_inputs(collection,audit)
        result['lending'] = {'collection':{'type':'FeatureCollection','features':[
            {'type':'Feature','geometry':f['geometry'],'properties':{k:f['properties'].get(k) for k in
                ('geoid','n_decisions','n_denied','display_status','display_denial_rate')}} for f in collection['features']]},
            'minimum':audit['minimum_display_decisions'],'year':'2024','county_summary':audit['county_summary']}
    except FileNotFoundError: result['limits'].append('The separate 2024 lending map is not prepared.')
    except (ValueError,OSError,KeyError): result['limits'].append('Lending geography failed its saved-source checks.')
    return result
