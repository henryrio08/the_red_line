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
const timers=new Map();
global.setTimeout=(fn,ms)=> { const timer={fn,ms};timers.set(timer,timer);return timer; };
global.clearTimeout=timer=>timers.delete(timer);
global.fetch=(path,options)=>new Promise((resolve,reject)=> {
  pending.push({path,signal:options.signal,resolve:value=>resolve({ok:true,json:async()=>value}),reject});
  options.signal.addEventListener('abort',()=>reject(new DOMException('aborted','AbortError')),{once:true});
});
const collection=id=>({type:'FeatureCollection',features:[{id}]});
global.request=()=>new Promise((resolve,reject)=>pending.push({resolve,reject}));
(async()=>{
  assert.equal(mapCitation('javascript:alert(1)'),null);
  assert.equal(mapCitation('file:///private/notes.json'),null);
  assert.equal(mapCitation('https://example.org/source'),'https://example.org/source');
  const panel=new PropertyMap();
  panel.updateSelection=()=>{}; // Selection presentation is exercised by its dedicated driver.
  const facts=panel.facts({BEDROOMS:0,BATHS:0,POWDER_ROOMS:0,BLDG_AREA:'1130.00000',LOT_AREA:'0',C_A_TOTAL:'0'});
  assert.equal(facts.children[1].children[1].textContent,'$0');
  assert.equal(facts.children[2].children[1].textContent,'1,130 sq ft');
  assert.equal(facts.children[4].children[1].textContent,'0');
  assert.equal(facts.children[5].children[1].textContent,'0 / 0');
  assert.equal(facts.children[6].children[1].textContent,'Not established (source: 0)');
  const shapes=[];
  panel.map={getZoom:()=>17,getBounds:()=>({getWest:()=>-87.963,getSouth:()=>43.045,getEast:()=>-87.961,getNorth:()=>43.047}),removeLayer(){},fitBounds(){}};
  panel.parcels={clearLayers(){shapes.length=0;},addData(value){shapes.push(value);},getLayers:()=>shapes};
  panel.renderParcels=result=> { shapes.length=0;shapes.push(result.collection); };
  panel.selected={bringToFront(){},clearLayers(){},addData(){throw new Error('Stale subject must not render');}};
  const first=panel.loadView(),second=panel.loadView();
  pending[1].resolve({state:'ready',collection:collection('latest'),message:'latest view'});await second;
  pending[0].resolve({state:'ready',collection:collection('stale'),message:'stale view'});await first;
  assert.deepEqual(shapes,[collection('latest')]);assert.equal(elements.get('map-status').textContent,'latest view');
  const failedView=panel.loadView();pending[2].reject(new Error('invented outage'));await failedView;
  assert.deepEqual(shapes,[collection('latest')]);assert.equal(elements.get('map-retry').hidden,false);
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
  // Progress polling is bounded and force-refresh applies only to the first call.
  const loading=panel.loadView(true);
  assert.match(pending[7].path,/refresh=1$/);
  pending[7].resolve({state:'loading',collection:null,refreshing:true,poll_after_ms:1500,message:'working'});await loading;
  assert.equal(panel.pollTimer.ms,1500);
  const polling=panel.pollTimer;timers.delete(polling);const poll=polling.fn();
  assert.ok(!pending[8].path.includes('refresh='));
  pending[8].resolve({state:'cached',collection:collection('saved'),checked_at_utc:'2026-12-31T00:00:00Z',refreshing:false,message:'saved while unavailable'});await poll;
  assert.deepEqual(shapes,[collection('saved')]);assert.equal(elements.get('map-retry').hidden,false);
  assert.equal(timers.size,0);

  // Moving away aborts the old HTTP request and ignores a late completion.
  const abandoned=panel.loadView();const abandonedCall=pending[9];
  panel.map.getZoom=()=>12;
  await panel.loadView();
  assert.equal(abandonedCall.signal.aborted,true);
  abandonedCall.resolve({state:'ready',collection:collection('abandoned'),message:'wrong view'});await abandoned;
  assert.deepEqual(shapes,[]);assert.match(elements.get('map-status').textContent,/Zoom in/);
  panel.map.getZoom=()=>17;

  // A local request deadline reveals retry without discarding earlier outlines.
  shapes.push(collection('retained'));
  panel.outlineCheckedAt='2026-12-31T00:00:00Z';
  const timedOut=panel.loadView();
  const deadline=[...timers.values()].find(timer=>timer.ms===8000);
  timers.delete(deadline);deadline.fn();await timedOut;
  assert.equal(pending[10].signal.aborted,true);
  assert.equal(elements.get('map-retry').hidden,false);
  assert.deepEqual(shapes,[collection('retained')]);assert.match(elements.get('map-status').textContent,/took too long/);
  assert.equal(timers.size,0);

  // Empty source results keep visible shapes; polling stops after twenty waits.
  const empty=panel.loadView();pending[11].resolve({state:'empty',collection:null,message:'no matching shapes',refreshing:false});await empty;
  assert.deepEqual(shapes,[collection('retained')]);assert.equal(elements.get('map-retry').hidden,false);
  assert.match(elements.get('map-status').textContent,/coverage of this view may be incomplete/);
  assert.match(elements.get('map-status').textContent,/2026-12-31T00:00:00Z/);
  const capped=panel.readView([-87.963,43.045,-87.961,43.047],panel.viewTicket,20);
  pending[12].resolve({state:'loading',collection:null,refreshing:true,message:'still working'});await capped;
  assert.equal(timers.size,0);assert.equal(elements.get('map-retry').hidden,false);
  assert.match(elements.get('map-status').textContent,/still running/);
  console.log('property map checks passed');
})().catch(error=>{console.error(error);process.exitCode=1;});
