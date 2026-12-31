/* Real selection presentation with invented geometry and no evidence writes. */
'use strict';
const assert=require('node:assert/strict');
const {PropertyMap}=require('../templates/property_map.js');
class Element {
  constructor(){this.children=[];this.attrs=new Map();this.textContent='';this.hidden=false;}
  append(node){this.children.push(node);}
  setAttribute(k,v){this.attrs.set(k,v);}
}
const elements=new Map(['map-selected','map-selected-address','map-selection-state','map-status'].map(id=>[id,new Element()]));
global.document={createElement:()=>new Element(),getElementById:id=>{assert.ok(elements.has(id),id);return elements.get(id);}};
const center={lat:43,lng:-88},bounds={getCenter:()=>center},removed=[];
let inView=true,fitted=0,previewsCleared=0;
const group=()=>({features:[],clearLayers(){this.features=[];},addData(data){this.features=data.features.slice();},bringToFront(){},getLayers(){return this.features;},getBounds:()=>bounds});
const labels=[];
global.L={tooltip:options=>{const label={options,setContent(node){this.content=node;return this;},setLatLng(point){this.point=point;return this;},addTo(){labels.push(this);return this;}};return label;}};
const panel=new PropertyMap();panel.map={getBounds:()=>({contains:()=>inView}),removeLayer:layer=>removed.push(layer),fitBounds(){fitted++;}};
panel.selected=group();panel.selectedHalo=group();panel.picker={clearPreview(){previewsCleared++;}};
panel.updateSelection();assert.equal(elements.get('map-selected').hidden,true);
panel.property={taxkey:'0000000001',address:'<b>INVENTED SUBJECT</b>',frozen:true};
const original=JSON.stringify(panel.property),geometry={features:[{id:'one'},{id:'two'}]};
panel.setSelectedGeometry(geometry);
assert.equal(labels.length,1);assert.equal(labels[0].options.interactive,false);assert.equal(labels[0].options.permanent,true);
assert.equal(labels[0].content.children[1].textContent,'<b>INVENTED SUBJECT</b>');assert.equal(labels[0].point,center);
assert.deepEqual(panel.selected.features,geometry.features);assert.deepEqual(panel.selectedHalo.features,geometry.features);
assert.equal(elements.get('map-selected-address').textContent,'<b>INVENTED SUBJECT</b>');
assert.equal(elements.get('map-selection-state').textContent,'Selected label in view');
inView=false;panel.updateSelection();assert.equal(elements.get('map-selection-state').textContent,'Selected label off screen');
panel.locateSelected();assert.equal(fitted,1);assert.equal(previewsCleared,1);assert.equal(labels.length,1);
assert.equal(JSON.stringify(panel.property),original);
panel.setSelectedGeometry(null);assert.equal(removed.length,1);assert.equal(panel.selectionLabel,null);assert.equal(panel.selectedHalo.features.length,0);
assert.equal(elements.get('map-selection-state').textContent,'Location unavailable');
panel.locateSelected();assert.equal(fitted,1);assert.match(elements.get('map-status').textContent,/recorded facts remain available/);
panel.setSelectedGeometry({features:[]});assert.equal(labels.length,1);
const pending=[];global.request=()=>new Promise((resolve,reject)=>pending.push({resolve,reject}));
(async()=>{
 const first=panel.locateSubject('0000000001',panel.reportTicket);
 assert.equal(elements.get('map-selection-state').textContent,'Locating selected parcel…');
 panel.reportTicket++;panel.property={taxkey:'0000000002',address:'INVENTED SECOND SUBJECT'};
 const second=panel.locateSubject('0000000002',panel.reportTicket);
 pending[1].resolve({geometry:{features:[{id:'new'}]}});await second;
 pending[0].resolve({geometry});await first;
 assert.deepEqual(panel.selected.features,[{id:'new'}]);assert.equal(labels.length,2);
 assert.equal(labels[1].content.children[0].textContent,'Selected · 0000000002');
 assert.equal(panel.locationPending,false);
 const failed=panel.locateSubject('0000000002',panel.reportTicket);pending[2].reject(new Error('invented failure'));await failed;
 assert.equal(elements.get('map-selection-state').textContent,'Location unavailable');assert.equal(panel.selectionLabel,null);
 assert.equal(panel.property.taxkey,'0000000002');assert.match(elements.get('map-status').textContent,/frozen report stays open/);
 console.log('map selection checks passed');
})().catch(error=>{console.error(error);process.exitCode=1;});
