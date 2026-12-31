/* Invented UI and delayed responses; no network or saved user evidence. */
'use strict';
const assert=require('node:assert/strict');
const {mapCitation,PropertyMap}=require('../templates/property_map.js');
class Element {
  constructor(){this.children=[];this.textContent='';}
  append(...nodes){this.children.push(...nodes);}
  replaceChildren(...nodes){this.children=[...nodes];}
}
const elements=new Map([['map-status',new Element()],['map-retry',new Element()]]);
global.document={createElement:()=>new Element(),getElementById:id=>elements.get(id)};
const pending=[];
global.request=()=>new Promise((resolve,reject)=>pending.push({resolve,reject}));
(async()=>{
  assert.equal(mapCitation('javascript:alert(1)'),null);
  assert.equal(mapCitation('file:///private/notes.json'),null);
  assert.equal(mapCitation('https://example.org/source'),'https://example.org/source');
  const panel=new PropertyMap();
  const facts=panel.facts({BEDROOMS:0,BATHS:0,POWDER_ROOMS:0,BLDG_AREA:'1130.00000',LOT_AREA:'0',C_A_TOTAL:'0'});
  assert.equal(facts.children[1].children[1].textContent,'$0');
  assert.equal(facts.children[2].children[1].textContent,'1,130 sq ft');
  assert.equal(facts.children[4].children[1].textContent,'0');
  assert.equal(facts.children[5].children[1].textContent,'0 / 0');
  assert.equal(facts.children[6].children[1].textContent,'Not established (source: 0)');
  const shapes=[];
  panel.map={getZoom:()=>17,getBounds:()=>({getWest:()=>-87.963,getSouth:()=>43.045,getEast:()=>-87.961,getNorth:()=>43.047}),removeLayer(){},fitBounds(){}};
  panel.parcels={clearLayers(){shapes.length=0;},addData(value){shapes.push(value);}};
  panel.selected={bringToFront(){},clearLayers(){},addData(){throw new Error('Stale subject must not render');}};
  const first=panel.loadView(),second=panel.loadView();
  pending[1].resolve({collection:'latest',message:'latest view'});await second;
  pending[0].resolve({collection:'stale',message:'stale view'});await first;
  assert.deepEqual(shapes,['latest']);assert.equal(elements.get('map-status').textContent,'latest view');
  const failedView=panel.loadView();pending[2].reject(new Error('invented outage'));await failedView;
  assert.deepEqual(shapes,['latest']);assert.equal(elements.get('map-retry').hidden,false);
  assert.match(elements.get('map-status').textContent,/view may be incomplete/);
  const subject=panel.locateSubject('1111111111',panel.reportTicket);
  panel.reportTicket++;
  pending[3].resolve({geometry:{features:[]}});await subject;
  const locations=[];
  global.L={geoJSON:geometry=>({addTo(){locations.push(geometry);return this;},getLayers:()=>[],})};
  const comparison1=panel.locateComparison('2222222222'),comparison2=panel.locateComparison('3333333333');
  pending[5].resolve({geometry:'latest comparison'});await comparison2;
  pending[4].resolve({geometry:'old comparison'});await comparison1;
  assert.deepEqual(locations,['latest comparison']);
  const comparison3=panel.locateComparison('4444444444');panel.reportTicket++;
  pending[6].resolve({geometry:'wrong report'});await comparison3;
  assert.deepEqual(locations,['latest comparison']);
  console.log('property map checks passed');
})().catch(error=>{console.error(error);process.exitCode=1;});
