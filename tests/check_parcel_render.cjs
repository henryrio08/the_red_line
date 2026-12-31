/* Actual reconciliation and viewport reuse with invented Leaflet/DOM objects. */
'use strict';
const assert=require('node:assert/strict');
const {PropertyMap,containsMapView}=require('../templates/property_map.js');
const elements=new Map(['map-status','map-retry'].map(id=>[id,{textContent:'',hidden:false}]));
global.document={createElement:()=>({textContent:''}),getElementById:id=>elements.get(id)};
const selected=[];
global.window={openMapProperty:key=>selected.push(key)};
const feature=(id,x=0,key=String(id).padStart(10,'0'))=>({type:'Feature',properties:{object_id:id,taxkey:key,source_geometry_date:1},geometry:{type:'Polygon',coordinates:[[[x,0],[x+1,0],[x+1,1],[x,0]]]}});
const panel=new PropertyMap();
const layers=new Set();let added=0,removed=0,cleared=0;
panel.parcels={
  addData(feature){
    added++;
    const events=new Map();const path={attributes:new Map(),handlers:new Map(),setAttribute(k,v){this.attributes.set(k,v);},addEventListener(k,v){this.handlers.set(k,v);}};
    const layer={feature,events,path,bindTooltip(node){this.tooltip=node;},on(name,fn){events.set(name,fn);},getElement:()=>path};
    panel.bindParcel(feature,layer);layers.add(layer);events.get('add')();
  },
  removeLayer(layer){assert.ok(layers.delete(layer));removed++;},
  clearLayers(){layers.clear();cleared++;},getLayers:()=>[...layers],
};
panel.selected={bringToFront(){}};
const data=(features,version)=>({collection:{type:'FeatureCollection',features},data_version:version});
(async()=>{
  const initial=data([feature(1),feature(2),feature(3)],'one');panel.renderParcels(initial);
  assert.equal(added,3);assert.equal(removed,0);
  const first=panel.parcelEntries.get(1).layer,second=panel.parcelEntries.get(2).layer;
  panel.renderParcels(initial);assert.equal(added,3);assert.equal(removed,0);
  panel.renderParcels(data(initial.collection.features.map(f=>JSON.parse(JSON.stringify(f))),'same-content'));
  assert.equal(panel.parcelEntries.get(1).layer,first);assert.equal(added,3);assert.equal(removed,0);
  const reordered=initial.collection.features.map(f=>({...f,geometry:{coordinates:f.geometry.coordinates,type:f.geometry.type}}));
  panel.renderParcels(data(reordered,'different-field-order'));
  assert.equal(panel.parcelEntries.get(1).layer,first);assert.equal(added,3);assert.equal(removed,0);
  const dateOnly=feature(1);dateOnly.properties.source_geometry_date=99;
  panel.renderParcels(data([dateOnly,feature(2,1),feature(4)],'changed'));
  assert.equal(added,5);assert.equal(removed,2);assert.equal(cleared,0);
  assert.equal(panel.parcelEntries.get(1).layer,first);assert.notEqual(panel.parcelEntries.get(2).layer,second);
  assert.equal(first.feature.properties.source_geometry_date,99);
  assert.equal(first.path.attributes.get('data-parcel-object'),'1');
  first.path.handlers.get('keydown')({key:'Enter',preventDefault(){}});assert.deepEqual(selected,['0000000001']);
  const locateSelected=panel.locateSelected;let subjectReturns=0;
  panel.property={taxkey:'0000000001',address:'INVENTED FROZEN SUBJECT'};panel.locateSelected=()=>subjectReturns++;
  first.events.get('click')();first.path.handlers.get('keydown')({key:'Enter',preventDefault(){}});
  assert.equal(subjectReturns,2);assert.deepEqual(selected,['0000000001']);
  assert.equal(panel.property.address,'INVENTED FROZEN SUBJECT');panel.property=null;panel.locateSelected=locateSelected;
  panel.renderParcels(data([feature(1,0,'0000000011'),feature(2,1),feature(4)],'new-key'));
  assert.notEqual(panel.parcelEntries.get(1).layer,first);
  panel.parcelEntries.get(1).layer.events.get('click')();assert.equal(selected.at(-1),'0000000011');

  panel.clearParcels();
  const bulk=Array.from({length:500},(_,i)=>feature(i+1,i));panel.renderParcels(data(bulk,'bulk'));
  const kept=panel.parcelEntries.get(250).layer,addedBefore=added,removedBefore=removed;
  const changed=bulk.slice();changed[124]=feature(125,999);panel.renderParcels(data(changed,'bulk-one-change'));
  assert.equal(added-addedBefore,1);assert.equal(removed-removedBefore,1);
  assert.equal(panel.parcelEntries.get(250).layer,kept);assert.equal(layers.size,500);

  const outer=[-87.964,43.044,-87.960,43.048],inner=[-87.963,43.045,-87.961,43.047];
  assert.ok(containsMapView(outer,inner));
  for (const bad of [null,[1,2],[NaN,43,-87,44],[0,0,-1,1]])assert.equal(containsMapView(bad,inner),false);
  assert.equal(containsMapView(outer,[-87.963,43.045,-87.959,43.047]),false);
  const realNow=Date.now;let now=1800000000000;Date.now=()=>now;
  try {
    panel.outlineCoverage=outer;panel.outlineCheckedAt=new Date(now-1000).toISOString();panel.outlinesReusable=true;
    panel.map={getZoom:()=>18,getBounds:()=>({getWest:()=>inner[0],getSouth:()=>inner[1],getEast:()=>inner[2],getNorth:()=>inner[3]})};
    global.fetch=()=>{throw new Error('Covered local pan must not request HTTP');};
    let listUpdates=0;panel.picker={renderList(){listUpdates++;},update(){},highlight(){}};
    assert.ok(panel.canReuseView(inner));await panel.loadView();assert.equal(listUpdates,1);assert.match(elements.get('map-status').textContent,/Using checked outlines/);
    now+=15*60*1000;assert.equal(panel.canReuseView(inner),false);
    panel.outlineCheckedAt=new Date(now+120000).toISOString();assert.equal(panel.canReuseView(inner),false);
    panel.clearParcels();assert.equal(layers.size,0);assert.equal(panel.parcelEntries.size,0);assert.equal(panel.parcelVersion,null);assert.equal(panel.outlineCoverage,null);assert.equal(panel.outlinesReusable,false);
  } finally {Date.now=realNow;}
  console.log('parcel render checks passed');
})().catch(error=>{console.error(error);process.exitCode=1;});
