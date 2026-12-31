/* Invented DOM/layers: browsing and preview never replace active evidence. */
'use strict';
const assert=require('node:assert/strict');
const {PropertyPicker,propertyLabel,filterPropertyRows,checkedPropertyLabels}=require('../templates/property_picker.js');
class Element {
  constructor(){this.children=[];this.events=new Map();this.attrs=new Map();this.value='';this.textContent='';this.hidden=false;this.disabled=false;this.isConnected=true;this.classes=new Set();this.classList={add:value=>this.classes.add(value),remove:value=>this.classes.delete(value)};}
  set innerHTML(_){throw new Error('Labels must be text, never markup');}
  append(...nodes){this.children.push(...nodes);}
  replaceChildren(...nodes){this.children=[...nodes];}
  setAttribute(key,value){this.attrs.set(key,String(value));}
  addEventListener(key,value){this.events.set(key,value);}
  focus(){document.activeElement=this;}
  scrollIntoView(){}
}
const ids=['browse-filter','browse-prev','browse-next','browse-retry','browse-source','browse-list','browse-summary','browse-count','browse-pages','map-preview','preview-heading','preview-identity','preview-note','preview-close','preview-select','browse-selection','browse-selection-address','browse-selection-note','browse-selected-locate','browse-selected-show'];
const elements=new Map(ids.map(id=>[id,new Element()]));const canvas=new Element();
global.document={activeElement:null,createElement:()=>new Element(),getElementById:id=>{assert.ok(elements.has(id),id);return elements.get(id);},querySelector:()=>canvas};
const selected=[];global.window={openMapProperty:key=>selected.push(key)};
const requests=[],timers=new Set();global.setTimeout=fn=>{timers.add(fn);return fn;};global.clearTimeout=fn=>timers.delete(fn);
global.fetch=(path,options)=>new Promise((resolve,reject)=>{requests.push({path,resolve:data=>resolve({ok:true,json:async()=>data}),reject});options.signal.addEventListener('abort',()=>reject(new DOMException('aborted','AbortError')));});
const preview={features:[],addTo(){return this;},clearLayers(){this.features=[];},addData(data){this.features=data.features;},bringToFront(){},getBounds(){return {kind:'loaded-bounds'};}};
global.L={geoJSON:()=>preview};
const owner={returned:0,locateSelected(){this.returned++;},note:'invented unsaved note',property:{taxkey:'0000000001'},parcelEntries:new Map(),map:{getBounds:()=>({}),fitBounds(bounds){this.fitted=bounds;}},text(parent,value,tag){const node=new Element();node.textContent=String(value);parent.append(node);return node;},status(message){this.message=message;}};
for(let i=1;i<=12;i++){
 const key=String(i).padStart(10,'0'),path=new Element(),feature={type:'Feature',properties:{taxkey:key},geometry:{type:'Polygon',coordinates:[]}};
 const layer={feature,getBounds:()=>({intersects:()=>true}),getElement:()=>path,setStyle(style){this.style=style;}};
 owner.parcelEntries.set(i,{layer,label:new Element()});
}
const records=[...owner.parcelEntries.values()].map((entry,i)=>({taxkey:entry.layer.feature.properties.taxkey,address:(100+i)+' N TEST ST',assessment_year:'2026',record_state:'found',record_count:1}));
const source=(properties,id='invented-1')=>({properties,snapshot_id:id,source_modified:'invented source date',retrieved_at_utc:'2026-12-31T00:00:00Z'});
(async()=>{
 assert.equal(propertyLabel(null,'0000000001'),'Parcel 0000000001');
 assert.equal(filterPropertyRows([{taxkey:'0000000001',label:'100 N TEST ST'}],'000-0000-001').length,1);
 const picker=new PropertyPicker(owner);picker.init();
 const first=picker.loadLabels(records.map(row=>row.taxkey));requests[0].resolve(source(records));await first;
 assert.equal(elements.get('browse-list').children.length,8);assert.equal(elements.get('browse-prev').disabled,true);assert.equal(elements.get('browse-next').disabled,false);
 elements.get('browse-next').events.get('click')();assert.equal(elements.get('browse-list').children.length,4);
 elements.get('browse-filter').value='no matching street';elements.get('browse-filter').events.get('input')();assert.equal(elements.get('browse-list').children.length,0);
 elements.get('browse-filter').value='';elements.get('browse-filter').events.get('input')();assert.equal(elements.get('browse-list').children.length,8);
 assert.equal(picker.rowControls[0].badge.textContent,'Selected home');assert.equal(picker.selectControls[0].button.disabled,true);
 picker.selectControls[0].button.events.get('click')();assert.equal(selected.length,0);
 picker.preview(owner.property.taxkey);assert.equal(owner.returned,1);assert.equal(picker.previewKey,null);
 owner.property={taxkey:records[10].taxkey,address:'INVENTED FROZEN ADDRESS'};elements.get('browse-filter').value='100';picker.renderList();
 assert.match(elements.get('browse-selection-note').textContent,/Hidden by this filter/);
 elements.get('browse-selected-show').events.get('click')();assert.equal(picker.page,1);assert.equal(elements.get('browse-filter').value,'');
 assert.equal(document.activeElement,picker.rowControls.find(row=>row.key===owner.property.taxkey).item);
 assert.equal(elements.get('browse-selection-address').textContent,'INVENTED FROZEN ADDRESS');
 owner.property={taxkey:'9999999999',address:'INVENTED OFFSCREEN'};picker.renderList();assert.equal(elements.get('browse-selected-show').hidden,true);assert.match(elements.get('browse-selection-note').textContent,/Outside these loaded/);
 owner.property={taxkey:'0000000001'};picker.page=0;picker.renderList();
 const key=records[1].taxkey;const trigger=new Element();document.activeElement=trigger;
 picker.preview(key);assert.equal(owner.map.fitted.kind,'loaded-bounds');assert.equal(owner.note,'invented unsaved note');assert.equal(selected.length,0);
 assert.equal(preview.features.length,1);assert.equal(elements.get('map-preview').hidden,false);
 assert.equal(picker.rowControls.find(row=>row.key===key).badge.textContent,'Preview only');
 elements.get('preview-select').events.get('click')();assert.deepEqual(selected,[key]);
 picker.clearPreview(true);assert.equal(document.activeElement,trigger);assert.equal(elements.get('map-preview').hidden,true);
 picker.labels.set(key,{...records[1],record_state:'ambiguous',address:''});picker.preview(key);
 assert.equal(elements.get('preview-select').disabled,true);elements.get('preview-select').events.get('click')();assert.equal(selected.length,1);
 elements.get('browse-filter').value=key;picker.renderList();const unavailable=picker.selectControls.find(control=>control.key===key);assert.equal(unavailable.button.disabled,true);
 unavailable.button.disabled=false;picker.refreshControls();assert.equal(unavailable.button.disabled,true);
 unavailable.button.events.get('click')();assert.equal(selected.length,1);
 elements.get('browse-filter').value='';picker.renderList();
 picker.previewTrigger.isConnected=false;picker.clearPreview(true);assert.equal(document.activeElement,elements.get('browse-summary'));
 picker.highlight(records[0].taxkey);assert.equal(owner.parcelEntries.get(1).layer.style.weight,2);assert.ok(picker.rowControls[0].item.classes.has('highlighted-parcel'));picker.highlight(null);assert.equal(owner.parcelEntries.get(1).layer.style.weight,1);assert.equal(picker.rowControls[0].item.classes.has('highlighted-parcel'),false);
 // A delayed old label reply must not replace a newer source's labels.
 const old=picker.loadLabels([records[0].taxkey]),latest=picker.loadLabels([records[0].taxkey]);
 requests[2].resolve(source([{...records[0],address:'<b>INVENTED PLAIN TEXT</b>'}],'invented-new'));await latest;
 requests[1].resolve(source(records,'old-source'));await old;
 assert.equal(picker.labels.size,1);assert.equal(picker.labels.get(records[0].taxkey).address,'<b>INVENTED PLAIN TEXT</b>');
 assert.ok(owner.parcelEntries.get(1).label.textContent.includes('<b>INVENTED PLAIN TEXT</b>'));
 assert.ok(owner.parcelEntries.get(1).layer.getElement().attrs.get('aria-label').includes('INVENTED PLAIN TEXT'));
 const before=picker.labels.get(records[0].taxkey);
 const malformed=picker.loadLabels([records[0].taxkey]);requests[3].resolve(source([],'bad-source'));await malformed;
 assert.equal(picker.labels.get(records[0].taxkey),before);assert.equal(picker.source.snapshot_id,'invented-new');
 for(const bad of [source([{...records[0],OWNER:'no'}]),source([{...records[0],record_count:2}]),source([{...records[0],taxkey:records[1].taxkey}])])assert.throws(()=>checkedPropertyLabels(bad,[records[0].taxkey]));
 const failed=picker.loadLabels([records[0].taxkey]);requests[4].reject(new Error('invented labels unavailable'));await failed;
 assert.equal(elements.get('browse-retry').hidden,false);assert.match(elements.get('browse-source').textContent,/2026-12-31T00:00:00Z/);assert.equal(picker.labels.size,1);assert.equal(owner.note,'invented unsaved note');assert.equal(timers.size,0);
 console.log('property picker checks passed');
})().catch(error=>{console.error(error);process.exitCode=1;});
