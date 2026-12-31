/* Address labels are browsing aids; selection always uses the existing guarded path. */
'use strict';

function propertyLabel(record, key) {
  return record && record.record_state==='found' && record.address ? record.address : 'Parcel '+key;
}

function filterPropertyRows(rows, query) {
  const text=query.trim().toLocaleLowerCase('en-US');
  const normalized=/^\d{3}-\d{4}-\d{3}$/.test(text) ? text.replaceAll('-','') : text;
  const tokens=normalized.split(/\s+/).filter(Boolean);
  return rows.filter(row=>tokens.every(token=>(row.label+' '+row.taxkey).toLocaleLowerCase('en-US').includes(token)));
}

function checkedPropertyLabels(data, keys) {
  const wanted=new Set(keys), seen=new Set();
  const fail=()=> {throw new Error('The local address-label response was incomplete or invalid.');};
  if(!data || typeof data.snapshot_id!=='string' || !data.snapshot_id || !Array.isArray(data.properties) || data.properties.length!==wanted.size)fail();
  for(const record of data.properties) {
    if(!record || Object.keys(record).length!==5 || !['taxkey','address','assessment_year','record_state','record_count'].every(key=>Object.hasOwn(record,key)))fail();
    if(!wanted.has(record.taxkey) || seen.has(record.taxkey) || typeof record.address!=='string' || !(record.assessment_year===null || typeof record.assessment_year==='string') || !Number.isInteger(record.record_count))fail();
    if(!(record.record_state==='found' && record.record_count===1 || record.record_state==='missing' && record.record_count===0 || record.record_state==='ambiguous' && record.record_count>=2))fail();
    seen.add(record.taxkey);
  }
  return data.properties;
}

class PropertyPicker {
  constructor(owner) {
    this.owner=owner; this.labels=new Map(); this.source=null;
    this.labelTicket=0; this.labelController=null; this.requestSignature=null;
    this.page=0; this.pageCount=0; this.visibleSignature=null; this.previewKey=null;
    this.previewLayer=null; this.previewTrigger=null; this.hovered=[]; this.selectControls=[]; this.rowControls=[];
  }
  init() {
    this.previewLayer=L.geoJSON(null,{interactive:false,style:{color:'#8a5c20',weight:3,dashArray:'5 4',fillOpacity:.12}}).addTo(this.owner.map);
    document.getElementById('browse-filter').addEventListener('input',()=> {this.page=0;this.renderList();});
    document.getElementById('browse-prev').addEventListener('click',()=> {this.page=Math.max(0,this.page-1);this.renderList();});
    document.getElementById('browse-next').addEventListener('click',()=> {this.page=Math.min(Math.max(0,this.pageCount-1),this.page+1);this.renderList();});
    document.getElementById('browse-retry').addEventListener('click',()=> {this.requestSignature=null;this.update();});
    document.getElementById('browse-selected-locate').addEventListener('click',()=>this.owner.locateSelected());
    document.getElementById('browse-selected-show').addEventListener('click',()=> {
      const index=this.visibleRecords().findIndex(row=>this.owner.property && row.taxkey===this.owner.property.taxkey);
      if(index<0)return;
      document.getElementById('browse-filter').value='';this.page=Math.floor(index/8);this.renderList();
      const row=this.rowControls.find(row=>row.key===this.owner.property.taxkey);if(row)row.item.focus();
    });
    document.getElementById('preview-close').addEventListener('click',()=>this.clearPreview(true));
    document.getElementById('preview-select').addEventListener('click',()=> {if(this.previewKey && this.canSelect(this.previewKey))window.openMapProperty(this.previewKey);});
    this.renderList();
  }
  canSelect(key) {
    const record=this.labels.get(key);
    return !record || record.record_state==='found';
  }
  visibleRecords() {
    if (!this.owner.map) return [];
    const groups=new Map(), bounds=this.owner.map.getBounds();
    for (const entry of this.owner.parcelEntries.values()) {
      if (!entry.layer.getBounds().intersects(bounds)) continue;
      const key=entry.layer.feature.properties.taxkey, record=this.labels.get(key);
      groups.set(key,{taxkey:key,label:propertyLabel(record,key),record});
    }
    return [...groups.values()].sort((a,b)=>a.label.localeCompare(b.label,'en',{numeric:true}) || a.taxkey.localeCompare(b.taxkey));
  }
  update() {
    const keys=[...new Set([...this.owner.parcelEntries.values()].map(entry=>entry.layer.feature.properties.taxkey))].sort();
    const signature=keys.join(',')+'@'+this.owner.outlineCheckedAt;
    this.renderList();
    if (this.previewKey) this.previewLayer.bringToFront();
    if (!keys.length) {
      this.labelTicket++; if(this.labelController)this.labelController.abort();
      this.requestSignature=null; return;
    }
    if (signature!==this.requestSignature) {this.requestSignature=signature;this.loadLabels(keys);}
  }
  async loadLabels(keys) {
    const ticket=++this.labelTicket;
    if (this.labelController)this.labelController.abort();
    const controller=new AbortController();this.labelController=controller;
    let timedOut=false;
    const deadline=setTimeout(()=>{timedOut=true;controller.abort();},8000);
    document.getElementById('browse-source').textContent='Reading recorded addresses from the checked city snapshot…';
    document.getElementById('browse-retry').hidden=true;
    try {
      const response=await fetch('/api/map/labels?taxkeys='+encodeURIComponent(keys.join(',')),{signal:controller.signal,cache:'no-store'});
      const data=await response.json();if(!response.ok)throw new Error(data.error || 'Labels could not load');
      if(ticket!==this.labelTicket)return;
      const records=checkedPropertyLabels(data,keys);
      if(this.source && this.source.snapshot_id!==data.snapshot_id)this.labels.clear();
      this.source={snapshot_id:data.snapshot_id,source_modified:data.source_modified,retrieved_at_utc:data.retrieved_at_utc};
      for(const record of records) {this.labels.delete(record.taxkey);this.labels.set(record.taxkey,record);}
      while(this.labels.size>2000)this.labels.delete(this.labels.keys().next().value);
      this.decorateLayers();this.renderList();
      document.getElementById('browse-source').textContent='Address labels: city snapshot modified '+data.source_modified+' · retrieved (UTC) '+data.retrieved_at_utc+'. Labels and map outlines can have different dates.';
    } catch(error) {
      if(ticket!==this.labelTicket)return;
      const previous=this.source ? 'Earlier labels use the city snapshot modified '+this.source.source_modified+' · retrieved (UTC) '+this.source.retrieved_at_utc+'.' : 'No checked address labels are available; parcel numbers remain usable.';
      document.getElementById('browse-source').textContent='Address labels could not update. '+previous+' '+(timedOut ? 'The local request took too long.' : error.message);
      document.getElementById('browse-retry').hidden=false;
    } finally {clearTimeout(deadline);if(this.labelController===controller)this.labelController=null;}
  }
  decorateLayer(entry) {
    if(!entry)return;
    const key=entry.layer.feature.properties.taxkey, selected=this.owner.property && this.owner.property.taxkey===key;
    const label=selected && this.owner.property.address ? this.owner.property.address : propertyLabel(this.labels.get(key),key);
    if(entry.label)entry.label.textContent=(selected ? 'Selected home · ' : '')+label+' · Parcel '+key;
    const path=entry.layer.getElement();
    if(path){path.setAttribute('aria-current',selected ? 'true' : 'false');path.setAttribute('aria-label',selected ? 'Return to selected home '+label+', parcel '+key : this.canSelect(key) ? 'Select property '+label+', parcel '+key : 'Preview parcel '+key+'; no unique current record');}
  }
  decorateLayers() {
    for(const entry of this.owner.parcelEntries.values())this.decorateLayer(entry);
    if(this.previewKey) {
      document.getElementById('preview-heading').textContent=propertyLabel(this.labels.get(this.previewKey),this.previewKey);
      this.refreshControls();
    }
  }
  renderList() {
    const nearby=this.visibleRecords();
    const signature=nearby.map(row=>row.taxkey).join(',');
    if(signature!==this.visibleSignature){this.page=0;this.visibleSignature=signature;}
    const rows=filterPropertyRows(nearby,document.getElementById('browse-filter').value);
    this.pageCount=Math.ceil(rows.length/8);this.page=Math.max(0,Math.min(this.page,Math.max(0,this.pageCount-1)));
    const start=this.page*8, list=document.getElementById('browse-list');list.replaceChildren();this.selectControls=[];this.rowControls=[];
    const selected=this.owner.property, selectedIndex=selected ? rows.findIndex(row=>row.taxkey===selected.taxkey) : -1;
    document.getElementById('browse-selection').hidden=!selected;
    document.getElementById('browse-selection-address').textContent=selected ? selected.address || 'Parcel '+selected.taxkey : '';
    document.getElementById('browse-selected-show').hidden=!selected || !nearby.some(row=>row.taxkey===selected.taxkey);
    document.getElementById('browse-selection-note').textContent=selected ? 'Parcel '+selected.taxkey+' · '+(selectedIndex>=0 ? 'Selected row is on page '+(Math.floor(selectedIndex/8)+1)+'.' : nearby.some(row=>row.taxkey===selected.taxkey) ? 'Hidden by this filter. Show selected in list clears the filter.' : 'Outside these loaded nearby candidates. Return to its checked location.') : '';
    document.getElementById('browse-summary').textContent='Browse this area · '+nearby.length+' loaded parcels';
    document.getElementById('browse-count').textContent=rows.length ? 'Showing '+(start+1)+'–'+Math.min(start+8,rows.length)+' of '+rows.length+' matching loaded parcels.' : nearby.length ? 'No loaded labels match that filter. Clear it or use the city-wide search above.' : 'No nearby outlines are loaded. Zoom closer or use the city-wide search above.';
    for(const row of rows.slice(start,start+8)) {
      const item=document.createElement('li');
      item.setAttribute('tabindex','-1');
      const badge=this.owner.text(item,'','span');badge.className='parcel-state';
      this.rowControls.push({item,badge,key:row.taxkey});
      item.addEventListener('mouseenter',()=>this.highlight(row.taxkey));item.addEventListener('mouseleave',()=>this.highlight(null));
      item.addEventListener('focusin',()=>this.highlight(row.taxkey));item.addEventListener('focusout',()=>this.highlight(null));
      this.owner.text(item,row.label,'strong');
      this.owner.text(item,'Parcel '+row.taxkey+(row.record && row.record.assessment_year ? ' · assessment '+row.record.assessment_year : ''),'small');
      if(row.record && row.record.record_state!=='found')this.owner.text(item,row.record.record_state==='missing' ? 'No matching record in the checked city snapshot.' : 'Multiple current records; exact selection needs review.','small');
      const actions=document.createElement('div');actions.className='parcel-actions';
      for(const [label,action] of [['Locate',()=>this.preview(row.taxkey)],['Select',()=>{if(this.canSelect(row.taxkey) && (!this.owner.property || this.owner.property.taxkey!==row.taxkey))window.openMapProperty(row.taxkey);}]]) {
        const button=document.createElement('button');button.type='button';button.textContent=label;
        button.setAttribute('aria-label',label+' '+row.label+', parcel '+row.taxkey);
        if(label==='Select'){button.disabled=!this.canSelect(row.taxkey);this.selectControls.push({button,key:row.taxkey});}
        button.addEventListener('click',action);actions.append(button);
      }
      item.append(actions);list.append(item);
    }
    this.refreshControls();
  }
  refreshControls() {
    for(const {button,key} of this.selectControls){const selected=this.owner.property && this.owner.property.taxkey===key;button.disabled=selected || !this.canSelect(key);button.textContent=selected ? 'Selected' : 'Select';}
    for(const {item,badge,key} of this.rowControls) {
      const selected=this.owner.property && this.owner.property.taxkey===key, preview=this.previewKey===key;
      item.setAttribute('aria-current',selected ? 'true' : 'false');
      item.classList[selected ? 'add' : 'remove']('current-parcel');item.classList[preview ? 'add' : 'remove']('preview-parcel');
      badge.hidden=!selected && !preview;badge.textContent=selected ? 'Selected home' : preview ? 'Preview only' : '';
    }
    document.getElementById('browse-prev').disabled=this.page<=0;
    document.getElementById('browse-next').disabled=this.pageCount===0 || this.page>=this.pageCount-1;
    document.getElementById('browse-pages').hidden=this.pageCount<=1;
    document.getElementById('preview-select').disabled=!this.previewKey || !this.canSelect(this.previewKey);
  }
  highlight(key) {
    for(const layer of this.hovered)layer.setStyle({color:'#596b5b',weight:1,fillColor:'#fffdf7',fillOpacity:.55});
    this.hovered=[];
    for(const row of this.rowControls)row.item.classList[row.key===key ? 'add' : 'remove']('highlighted-parcel');
    if(key)for(const entry of this.owner.parcelEntries.values())if(entry.layer.feature.properties.taxkey===key) {
      entry.layer.setStyle({color:'#8a5c20',weight:2,fillOpacity:.7});this.hovered.push(entry.layer);
    }
  }
  preview(key) {
    if(this.owner.property && this.owner.property.taxkey===key){this.owner.locateSelected();return;}
    const features=[...this.owner.parcelEntries.values()].filter(entry=>entry.layer.feature.properties.taxkey===key).map(entry=>entry.layer.feature);
    if(!features.length){this.owner.status('That outline is no longer loaded. Search its parcel number to select the exact property.');return;}
    this.previewTrigger=document.activeElement;this.previewKey=key;
    this.previewLayer.clearLayers();this.previewLayer.addData({type:'FeatureCollection',features});this.previewLayer.bringToFront();
    document.getElementById('map-preview').hidden=false;document.querySelector('.map-canvas').classList.add('has-preview');
    document.getElementById('preview-heading').textContent=propertyLabel(this.labels.get(key),key);
    const record=this.labels.get(key);
    document.getElementById('preview-identity').textContent='Parcel '+key+' · '+features.length+' loaded '+(features.length===1 ? 'outline.' : 'outlines.');
    document.getElementById('preview-note').textContent=record && record.record_state!=='found' ? 'A unique current property record is unavailable. The active report and notes stay open.' : 'Map preview only. Select this property to open its checked facts. Your current report and notes stay open until you choose.';
    this.refreshControls();
    this.owner.map.fitBounds(this.previewLayer.getBounds(),{padding:[40,40],maxZoom:18});
    document.getElementById('preview-heading').focus({preventScroll:true});document.getElementById('map-preview').scrollIntoView({block:'nearest'});
  }
  clearPreview(restoreFocus=false) {
    if(this.previewLayer)this.previewLayer.clearLayers();this.previewKey=null;
    document.getElementById('map-preview').hidden=true;document.querySelector('.map-canvas').classList.remove('has-preview');
    this.refreshControls();
    if(restoreFocus) {
      const target=this.previewTrigger && this.previewTrigger.isConnected ? this.previewTrigger : document.getElementById('browse-summary');
      target.focus({preventScroll:true});target.scrollIntoView({block:'nearest'});
    }
  }
}
if(typeof module!=='undefined' && module.exports)module.exports={propertyLabel,filterPropertyRows,checkedPropertyLabels,PropertyPicker};
