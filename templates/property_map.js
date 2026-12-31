/* The browsing map never recalculates frozen report evidence. */
'use strict';

function mapCitation(value) {
  try { const url = new URL(value); return ['https:','http:'].includes(url.protocol) ? url.href : null; }
  catch (_) { return null; }
}

async function requestParcelView(path, signal) {
  const response = await fetch(path, {signal, cache:'no-store'});
  const value = await response.json();
  if (!response.ok) throw new Error(value.error || 'The local parcel request could not finish.');
  return value;
}

function containsMapView(outer, inner) {
  const valid=b=>Array.isArray(b) && b.length===4 && b.every(Number.isFinite) && b[0]<b[2] && b[1]<b[3];
  return valid(outer) && valid(inner) && outer[0]<=inner[0] && outer[1]<=inner[1] && outer[2]>=inner[2] && outer[3]>=inner[3];
}

function parcelFingerprint(feature) {
  return JSON.stringify([feature.geometry.type,feature.geometry.coordinates,feature.properties.taxkey]);
}

class PropertyMap {
  constructor() {
    this.map = null; this.layers = {}; this.context = null; this.property = null;
    this.viewTicket = 0; this.reportTicket = 0; this.comparisonTicket = 0; this.timer = null;
    this.pollTimer = null; this.controller = null; this.outlineCheckedAt = null;
    this.parcels = null; this.selected = null; this.comparisons = null;
    this.parcelEntries = new Map(); this.parcelVersion = null;
    this.outlineCoverage = null; this.outlinesReusable = false; this.resizeObserver = null; this.picker = null;
    this.selectedHalo = null; this.selectionLabel = null; this.locationPending = false;
  }
  text(parent, value, tag = 'p') {
    const node = document.createElement(tag); node.textContent = String(value); parent.append(node); return node;
  }
  status(message) { document.getElementById('map-status').textContent = message; }
  async init() {
    if (typeof L === 'undefined') { this.status('The local map library could not load. Address search and evidence tools are still available.'); return; }
    this.map = L.map('property-map',{scrollWheelZoom:false}).setView([43.046,-87.962],17);
    if (typeof PropertyPicker !== 'undefined') {this.picker=new PropertyPicker(this);this.picker.init();}
    this.parcels = L.geoJSON(null,{style:{color:'#596b5b',weight:1,fillColor:'#fffdf7',fillOpacity:.55},
      onEachFeature:(feature,layer)=>this.bindParcel(feature,layer)}).addTo(this.map);
    this.selectedHalo = L.geoJSON(null,{interactive:false,style:{color:'#fffdf7',weight:8,opacity:.95,fillOpacity:0}}).addTo(this.map);
    this.selected = L.geoJSON(null,{interactive:false,style:{color:'#a02e28',weight:3,fillColor:'#a02e28',fillOpacity:.15}}).addTo(this.map);
    L.control.scale({position:'bottomleft'}).addTo(this.map);
    if (typeof ResizeObserver !== 'undefined') {
      this.resizeObserver=new ResizeObserver(()=>this.map.invalidateSize({pan:false,debounceMoveend:true}));
      this.resizeObserver.observe(document.getElementById('property-map'));
    }
    this.map.on('movestart',()=>this.cancelView());
    this.map.on('moveend',()=> { this.updateSelection(); clearTimeout(this.timer); this.timer = setTimeout(()=>this.loadView(),180); });
    document.getElementById('map-home').addEventListener('click',()=>this.map.setView([43.06,-87.97],11));
    document.getElementById('map-retry').addEventListener('click',()=>this.loadView(true));
    document.getElementById('map-refresh').addEventListener('click',()=>this.loadView(true));
    document.getElementById('map-selected').addEventListener('click',()=>this.locateSelected());
    for (const kind of ['history','lending']) document.getElementById('layer-'+kind).addEventListener('change',()=>this.toggle(kind));
    this.loadView();
    try {
      this.context = await request('/api/map/layers');
      const lending = this.context.lending;
      if (lending) L.geoJSON(lending.collection,{interactive:false,style:{color:'#aeb6a5',weight:.6,fillOpacity:0}}).addTo(this.map).bringToBack();
    } catch (error) { this.status('Context layers unavailable: '+error.message); }
  }
  bindParcel(feature, layer) {
    const label=document.createElement('span');
    this.parcelEntries.set(feature.properties.object_id,{layer,label,signature:parcelFingerprint(feature)}); label.textContent='Parcel '+feature.properties.taxkey;
    const select=()=> {
      if(this.property && this.property.taxkey===feature.properties.taxkey)this.locateSelected();
      else if(this.picker && !this.picker.canSelect(feature.properties.taxkey))this.picker.preview(feature.properties.taxkey);
      else window.openMapProperty(feature.properties.taxkey);
    };
    layer.bindTooltip(label); layer.on('click',select);
    layer.on('mouseover',()=> {if(this.picker)this.picker.highlight(feature.properties.taxkey);});
    layer.on('mouseout',()=> {if(this.picker)this.picker.highlight(null);});
    layer.on('add',()=> {
      const path=layer.getElement();
      if (!path) return;
      path.setAttribute('tabindex','0'); path.setAttribute('role','button');
      path.setAttribute('aria-label','Select parcel '+feature.properties.taxkey);
      path.setAttribute('data-parcel-object',String(feature.properties.object_id));
      if(this.picker)this.picker.decorateLayer(this.parcelEntries.get(feature.properties.object_id));
      path.addEventListener('focus',()=> {if(this.picker)this.picker.highlight(feature.properties.taxkey);layer.openTooltip();});
      path.addEventListener('blur',()=> {if(this.picker)this.picker.highlight(null);layer.closeTooltip();});
      path.addEventListener('keydown',event=> { if (event.key==='Enter' || event.key===' ') { event.preventDefault(); select(); } });
    });
  }
  renderParcels(result) {
    if (result.data_version && result.data_version===this.parcelVersion) return;
    const wanted=new Set();
    for (const feature of result.collection.features) {
      const id=feature.properties.object_id, signature=parcelFingerprint(feature);
      wanted.add(id);
      const entry=this.parcelEntries.get(id);
      if (entry && entry.signature===signature) { entry.layer.feature=feature; continue; }
      if (entry) { this.parcels.removeLayer(entry.layer); this.parcelEntries.delete(id); }
      this.parcels.addData(feature);
    }
    for (const [id,entry] of this.parcelEntries) if (!wanted.has(id)) {
      this.parcels.removeLayer(entry.layer); this.parcelEntries.delete(id);
    }
    this.parcelVersion=result.data_version || null;
    if (this.comparisons) this.comparisons.bringToFront();
    if (this.selectedHalo) this.selectedHalo.bringToFront();
    this.selected.bringToFront();
  }
  clearParcels() {
    if(this.picker)this.picker.highlight(null);
    this.parcels.clearLayers(); this.parcelEntries.clear(); this.parcelVersion=null;
    this.outlineCoverage=null; this.outlineCheckedAt=null; this.outlinesReusable=false;
    if(this.picker)this.picker.update();
  }
  canReuseView(bounds) {
    const age=Date.now()-Date.parse(this.outlineCheckedAt);
    return this.outlinesReusable && Number.isFinite(age) && age>=-60000 && age<15*60*1000 && containsMapView(this.outlineCoverage,bounds);
  }
  cancelView() {
    this.viewTicket += 1;
    clearTimeout(this.timer); clearTimeout(this.pollTimer);
    this.pollTimer = null;
    if (this.controller) this.controller.abort();
    this.controller = null;
  }
  async loadView(refresh = false) {
    if (!this.map) return;
    this.cancelView();
    if(this.picker)this.picker.renderList();
    const ticket = this.viewTicket;
    document.getElementById('map-retry').hidden=true;
    if (refresh) this.outlinesReusable=false;
    if (this.map.getZoom() < 16) { this.clearParcels(); this.status('Zoom in to a few blocks for parcel outlines, or search an address.'); return; }
    const b = this.map.getBounds();
    const bounds = [b.getWest(),b.getSouth(),b.getEast(),b.getNorth()];
    if (bounds[0] < -88.3 || bounds[2] > -87.6 || bounds[1] < 42.75 || bounds[3] > 43.3) {
      this.clearParcels(); this.status('This property source covers Milwaukee. Use View Milwaukee to return.'); return;
    }
    if (!refresh && this.canReuseView(bounds)) {
      if(this.picker)this.picker.update();
      this.status('Using checked outlines around this view · checked '+this.outlineCheckedAt+'.'); return;
    }
    this.status('Reading saved parcel outlines and checking this view…');
    await this.readView(bounds, ticket, 0, refresh);
  }
  async readView(bounds, ticket, attempt, refresh = false) {
    if (ticket !== this.viewTicket) return;
    const controller = new AbortController();
    this.controller = controller;
    let timedOut = false;
    const deadline = setTimeout(()=> { timedOut=true; controller.abort(); },8000);
    try {
      const path='/api/map/view?bbox='+encodeURIComponent(bounds.join(','))+(refresh ? '&refresh=1' : '');
      const result = await requestParcelView(path, controller.signal);
      if (ticket !== this.viewTicket) return;
      if (result.collection && result.collection.features.length) {
        this.renderParcels(result);
        this.outlineCheckedAt=result.checked_at_utc || null;
        this.outlineCoverage=result.coverage_bounds || null;
        this.outlinesReusable=!result.refreshing && result.state==='ready' && result.cache_status==='recent';
        if(this.picker)this.picker.update();
      } else if (result.state === 'zoom') this.clearParcels();
      const retained=!result.collection && this.parcels.getLayers().length && this.outlineCheckedAt;
      this.status(result.message+(retained ? ' Previously loaded outlines remain at their recorded locations, checked (UTC) '+this.outlineCheckedAt+'; coverage of this view may be incomplete.' : '')+(result.storage_note ? ' '+result.storage_note : ''));
      const retry=document.getElementById('map-retry');
      retry.hidden=result.refreshing || !['cached','empty','error'].includes(result.state);
      if (result.refreshing) {
        if (attempt < 20) {
          const delay=Math.max(1500,Math.min(5000,Number(result.poll_after_ms)||1500));
          this.pollTimer=setTimeout(()=>this.readView(bounds,ticket,attempt+1),delay);
        } else {
          retry.hidden=false;
          this.status('The city check is still running. Previously loaded shapes remain at their recorded locations; this view may be incomplete. Retry here when ready, or keep using address search and evidence tools.');
        }
      }
    } catch (error) { if (ticket === this.viewTicket) {
      document.getElementById('map-retry').hidden=false;
      this.status('New parcel outlines could not load: '+(timedOut ? 'the local map request took too long.' : error.message)+
        ' Previously loaded shapes remain at their recorded locations; this view may be incomplete.'+
        (this.outlineCheckedAt ? ' Outline check (UTC): '+this.outlineCheckedAt+'.' : '')+' Retry here or use address search.');
    } } finally {
      clearTimeout(deadline);
      if (this.controller === controller) this.controller=null;
    }
  }
  toggle(kind) {
    const box = document.getElementById('layer-'+kind), data = this.context && this.context[kind];
    if (!data) { box.checked = false; this.status('This '+kind+' layer is not prepared or failed source checks. Use Sources & data for setup.'); return; }
    if (!this.layers[kind]) {
      const grades = {A:'#569a86',B:'#6095bb',C:'#d1b15b',D:'#ae655b'};
      const colors = ['#f2eef9','#d7c6e8','#b39bd0','#8866b3','#58388b'];
      this.layers[kind] = L.geoJSON(data.collection,{style:f => {
        const p = f.properties;
        return kind === 'history' ? {color:grades[p.grade] || '#777',weight:1.5,fillOpacity:.2} :
          {color:'#776b81',weight:1,fillOpacity:.45,fillColor:p.display_status==='enough_data' ? colors[[.05,.10,.15,.20].filter(v=>p.display_denial_rate>=v).length] : p.display_status==='low_count' ? '#c7cdd5' : '#fafaf7'};
      },onEachFeature:(f,layer)=> {
        const p=f.properties, node=document.createElement('div');
        if (kind==='history') { this.text(node,'1937 archival area '+p.label,'strong'); this.text(node,'Historical evaluations document discrimination; they do not rate current residents or home quality.'); }
        else { this.text(node,'2024 tract '+p.geoid,'strong'); this.text(node,p.n_denied+' denied / '+p.n_decisions+' eligible decisions'); this.text(node,p.display_status==='enough_data' ? (p.display_denial_rate*100).toFixed(2)+'% denial rate' : p.display_status==='low_count' ? 'Rate not displayed: fewer than '+data.minimum+' decisions.' : 'No eligible decisions reported.'); }
        layer.bindPopup(node);
      }});
    }
    if (box.checked) this.layers[kind].addTo(this.map).bringToBack(); else this.map.removeLayer(this.layers[kind]);
    this.parcels.bringToFront(); if(this.selectedHalo)this.selectedHalo.bringToFront(); this.selected.bringToFront();
    const legend = document.getElementById('map-legend'); legend.replaceChildren();
    if (document.getElementById('layer-history').checked) this.text(legend,'1937 archival grades: A green · B blue · C yellow · D red. Outside the historical map is unmapped. '+this.context.history.credit);
    if (document.getElementById('layer-lending').checked) this.text(legend,'2024 denial rate: pale to dark purple <5%, 5–<10%, 10–<15%, 15–<20%, ≥20%. Gray: fewer than '+this.context.lending.minimum+' decisions. White: no eligible decisions. County scope; descriptive outcomes.');
    legend.hidden = !legend.childElementCount; this.map.invalidateSize();
  }
  facts(row) {
    const list = document.createElement('dl'); list.className = 'property-fact-grid';
    for (const [label,key,suffix] of [['Assessment year','YR_ASSMT',''],['Recorded tax assessment','C_A_TOTAL',''],['Building area','BLDG_AREA',' sq ft'],['Year built','YR_BUILT',''],['Bedrooms','BEDROOMS',''],['Full / half baths','BATHS',''],['Lot area','LOT_AREA',' sq ft'],['Recorded units','NR_UNITS','']]) {
      const item=document.createElement('div'); this.text(item,label,'dt');
      const raw=row[key], present=raw!==null && raw!==undefined && String(raw).trim()!=='';
      let value=present ? String(raw) : 'Not recorded';
      if (key==='C_A_TOTAL' && present && Number.isFinite(Number(raw)) && Number(raw)>=0) value=Number(raw).toLocaleString('en-US',{style:'currency',currency:'USD',maximumFractionDigits:0});
      if (suffix && present) value=Number(raw)===0 ? 'Not established (source: 0)' : (Number.isFinite(Number(raw)) ? Number(raw).toLocaleString('en-US',{maximumFractionDigits:2}) : value)+suffix;
      if (key==='BATHS') value=[row.BATHS,row.POWDER_ROOMS].map(v=>v!==null && v!==undefined && String(v).trim()!=='' ? String(v) : 'Not recorded').join(' / ');
      this.text(item,value,'dd'); list.append(item);
    }
    return list;
  }
  history(history) {
    const container=document.getElementById('property-history'); container.replaceChildren(); this.text(container,'Area history','h3');
    for (const card of history.cards || []) {
      const article=document.createElement('article'); article.className='map-history-card';
      this.text(article,card.scope,'small'); this.text(article,card.title,'h3'); this.text(article,card.body);
      for (const item of card.items || []) this.text(article,item,'p');
      const sources=document.createElement('ul');
      for (const source of card.sources || []) {
        const li=document.createElement('li'), url=mapCitation(source.url);
        if (url) { const a=document.createElement('a'); a.href=url; a.target='_blank'; a.rel='noopener noreferrer'; a.textContent=source.title; li.append(a); }
        else this.text(li,source.title || 'Source reference');
        sources.append(li);
      }
      article.append(sources); container.append(article);
    }
  }
  showProperty(data, fit = true, focus = true) {
    this.property=data;
    this.locationPending=false;
    if(this.picker){this.picker.clearPreview();this.picker.decorateLayers();this.picker.renderList();}
    this.comparisonTicket += 1;
    if (this.comparisons && this.map) { this.map.removeLayer(this.comparisons); this.comparisons=null; }
    const panel=document.getElementById('property-panel'); panel.hidden=false;
    document.getElementById('map-selected').hidden=false;
    document.getElementById('property-heading').textContent=data.address || 'Address not recorded';
    document.getElementById('property-identity').textContent='Parcel '+data.taxkey;
    document.getElementById('property-facts').replaceChildren(this.facts(data.property));
    const shapeCount=data.geometry ? data.geometry.features.length : null;
    document.getElementById('property-source').textContent=(data.frozen ? 'Frozen report facts. ' : 'Checked city snapshot. ')+'Source modified: '+(data.source_modified || 'Not recorded')+' · Retrieved (UTC): '+(data.retrieved_at_utc || 'Not recorded')+'. '+(data.geometry_error ? 'Parcel location unavailable: '+data.geometry_error : shapeCount===0 ? 'No matching parcel shape was returned.' : shapeCount>1 ? shapeCount+' shapes share this key; location needs review.' : '');
    this.history(data.history);
    this.setSelectedGeometry(data.geometry);
    if (this.map && data.geometry) {
      if (fit && this.selected.getLayers().length) this.map.fitBounds(this.selected.getBounds(),{padding:[50,50],maxZoom:18});
    }
    if (focus) { document.getElementById('property-heading').focus({preventScroll:true}); panel.scrollIntoView({block:'nearest'}); }
  }
  updateSelection() {
    const property=this.property, button=document.getElementById('map-selected');
    button.hidden=!property;
    document.getElementById('map-selected-address').textContent=property ? property.address || 'Parcel '+property.taxkey : '';
    if(property)button.setAttribute('title','Return to selected property: '+(property.address || property.taxkey)+' · Parcel '+property.taxkey);
    const hasShape=this.map && this.selected && this.selected.getLayers().length;
    document.getElementById('map-selection-state').textContent=!property ? 'Choose an outline or find a home.' : this.locationPending ? 'Locating selected parcel…' : !hasShape ? 'Location unavailable' : this.map.getBounds().contains(this.selected.getBounds().getCenter()) ? 'Selected label in view' : 'Selected label off screen';
  }
  setSelectedGeometry(geometry) {
    if(this.map) {
      this.selected.clearLayers();if(this.selectedHalo)this.selectedHalo.clearLayers();
      if(this.selectionLabel){this.map.removeLayer(this.selectionLabel);this.selectionLabel=null;}
      if(geometry) {
        if(this.selectedHalo){this.selectedHalo.addData(geometry);this.selectedHalo.bringToFront();}
        this.selected.addData(geometry);this.selected.bringToFront();
        if(this.property && this.selected.getLayers().length) {
          const label=document.createElement('div');
          this.text(label,'Selected · '+this.property.taxkey,'small');this.text(label,this.property.address || 'Address not recorded','strong');
          this.selectionLabel=L.tooltip({permanent:true,interactive:false,direction:'top',className:'selected-home-label',offset:[0,-8],opacity:1}).setContent(label).setLatLng(this.selected.getBounds().getCenter()).addTo(this.map);
        }
      }
    }
    this.updateSelection();
  }
  locateSelected() {
    if(this.picker)this.picker.clearPreview();
    if(this.map && this.selected.getLayers().length)this.map.fitBounds(this.selected.getBounds(),{padding:[50,50],maxZoom:18});
    else this.status('The selected property has no checked browsing-map location. Its recorded facts remain available.');
    this.updateSelection();
  }
  async openReport(report) {
    const ticket=++this.reportTicket;
    try {
      const data=await request('/api/map/report?report='+encodeURIComponent(report.report));
      if (ticket!==this.reportTicket) return;
      const source=data.sources.mprop;
      this.showProperty({taxkey:data.taxkey,address:report.address,property:data.property,history:data.neighborhood_history,
        source_modified:source.resource_last_modified,retrieved_at_utc:source.retrieved_at_utc,frozen:true},false,false);
      const container=document.getElementById('map-comparisons'); container.replaceChildren();
      this.text(container,'Comparison homes · '+report.sales_year+' sales','h3');
      const result=data.comparison_homes;
      this.text(container,result.displayed_count+' displayed from '+result.eligible_parcels+' eligible parcels. Ranked by recorded physical differences; condition remains unverified.','p');
      for (const c of result.candidate_pool.filter(c=>c.displayed)) {
        const item=document.createElement('article'); item.className='map-comparison';
        const p=c.property;
        const address=[p.HOUSE_NR_LO,p.SDIR,p.STREET,p.STTYPE].filter(Boolean).join(' ');
        this.text(item,'Physical rank '+c.rank+' · '+address,'h3');
        this.text(item,Number(c.sale.Sale_price).toLocaleString('en-US',{style:'currency',currency:'USD'})+' · recorded '+c.sale_date);
        this.text(item,'Parcel '+c.taxkey+' · building area '+c.features.building_area_sqft+' sq ft · difference '+(c.differences.building_area_sqft>0?'+':'')+c.differences.building_area_sqft+' sq ft.','p');
        const button=document.createElement('button'); button.type='button'; button.textContent='Locate comparison parcel';
        button.addEventListener('click',()=>this.locateComparison(c.taxkey)); item.append(button); container.append(item);
      }
      document.getElementById('report-address').focus({preventScroll:true});
      this.locateSubject(data.taxkey, ticket);
    } catch (error) { if (ticket===this.reportTicket) this.status('Report stays open. Its side-panel summary could not load: '+error.message); }
  }
  async locateSubject(key, ticket) {
    if (!this.map) return;
    this.locationPending=true;this.setSelectedGeometry(null);
    try {
      const data=await request('/api/map/property',{taxkey:key});
      if (ticket!==this.reportTicket || !data.geometry) return;
      this.setSelectedGeometry(data.geometry);
      if (this.selected.getLayers().length) this.map.fitBounds(this.selected.getBounds(),{padding:[50,50],maxZoom:18});
    } catch (_) { if (ticket===this.reportTicket) this.status('The frozen report stays open; its browsing-map location could not load.'); }
    finally {if(ticket===this.reportTicket){this.locationPending=false;this.updateSelection();}}
  }
  async locateComparison(key) {
    const ticket=this.reportTicket, comparisonTicket=++this.comparisonTicket;
    try {
      const data=await request('/api/map/property',{taxkey:key});
      if (ticket!==this.reportTicket || comparisonTicket!==this.comparisonTicket) return;
      if (this.map && data.geometry) {
        if (this.comparisons) this.map.removeLayer(this.comparisons);
        this.comparisons=L.geoJSON(data.geometry,{interactive:false,style:{color:'#58388b',weight:3,fillOpacity:.2}}).addTo(this.map);
        if (this.comparisons.getLayers().length) this.map.fitBounds(this.comparisons.getBounds(),{padding:[50,50],maxZoom:18});
        this.status('Comparison parcel '+key+' located in purple. Your selected report and notes stay open.');
      } else this.status('Comparison geometry unavailable; its recorded facts remain in the report.');
    } catch (error) { if (ticket===this.reportTicket && comparisonTicket===this.comparisonTicket) this.status('Comparison location could not load: '+error.message); }
  }
}
if (typeof module !== 'undefined' && module.exports) module.exports={mapCitation,requestParcelView,containsMapView,parcelFingerprint,PropertyMap};
if (typeof document !== 'undefined') document.addEventListener('DOMContentLoaded',()=> { window.redlineMap=new PropertyMap(); window.redlineMap.init(); });
