const assert = require('node:assert/strict');
const {filterTracts,initializeLendingMap} = require('../templates/lending_map.js');
const nodes = new Map();
for (const id of ['redline-search','redline-match-count','redline-no-matches','redline-map-slot','redline-map-status','redline-reset-view','invented-map']) {
  nodes.set(id,{value:'',textContent:'',hidden:false,disabled:true,listeners:{},addEventListener(type,fn){this.listeners[type]=fn;},append(node){this.child=node;}});
}
const rows = [{textContent:'55079000100 Tract 1 Rate displayed',hidden:false},{textContent:'55079000200 Tract 2 Low count',hidden:false}];
const original = rows.map(row=>row.textContent);
global.document = {getElementById:id=>nodes.get(id),querySelectorAll:()=>rows};
global.window = {};
initializeLendingMap('invented-map',[[1,2],[3,4]]);
assert.equal(nodes.get('redline-search').disabled,false);
assert.match(nodes.get('redline-map-status').textContent,/could not load/);
nodes.get('redline-search').value='  LOW COUNT  ';filterTracts();
assert.deepEqual(rows.map(row=>row.hidden),[true,false]);
assert.equal(nodes.get('redline-match-count').textContent,'Showing 1 of 2 tracts.');
nodes.get('redline-search').value='<script>';filterTracts();assert.equal(nodes.get('redline-no-matches').hidden,false);
nodes.get('redline-search').value='';filterTracts();assert.deepEqual(rows.map(row=>row.hidden),[false,false]);
assert.deepEqual(rows.map(row=>row.textContent),original);
const fits=[];let resized=0;
window['invented-map']={invalidateSize(){resized++;},fitBounds(bounds){fits.push(bounds);}};
const bounds=[[1,2],[3,4]];initializeLendingMap('invented-map',bounds);
assert.equal(resized,1);assert.equal(nodes.get('redline-map-slot').child,nodes.get('invented-map'));
assert.equal(nodes.get('redline-reset-view').disabled,false);
nodes.get('redline-reset-view').listeners.click();assert.deepEqual(fits,[bounds,bounds]);
process.stdout.write('lending map controls passed\n');
