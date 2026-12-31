/* Report switching in a small invented DOM: no service, real notes or saved outputs. */
const assert = require('node:assert/strict');
// Import before installing document so the page's startup requests do not run.
const {displayReport, resolveReportSwitch, updateChapter, openMapProperty} = require('../templates/app.js');

class Element {
  constructor(id = '') {
    this.id = id;
    this.children = [];
    this.hidden = false;
    this.open = true;
    this.textContent = '';
    this.files = [];
    this.attributes = new Map();
    this.classList = {toggle() {}};
    this.top = 0;
    this._value = '';
  }
  get value() { return this._value; }
  set value(value) {
    this._value = value;
    if (this.id === 'packet-notes' && value === '') this.files = [];
  }
  set innerHTML(value) { throw new Error('Supplied report text must not enter innerHTML'); }
  append(...nodes) { this.children.push(...nodes); }
  replaceChildren(...nodes) { this.children = [...nodes]; }
  setAttribute(name, value) { this.attributes.set(name, String(value)); }
  getAttribute(name) { return this.attributes.get(name) ?? null; }
  removeAttribute(name) { this.attributes.delete(name); }
  focus() { document.activeElement = this; }
  scrollIntoView(options) { this.scrollOptions = options; }
  getClientRects() { return this.hidden ? [] : [{top:this.top}]; }
  getBoundingClientRect() { return {top:this.top}; }
}

const ids = [
  'status', 'sales-year', 'workspace', 'report-address', 'report-context',
  'report-links', 'editor-result', 'packet-result', 'packet-notes',
  'packet-notes-text', 'notes-selection', 'report-switch', 'report-switch-target',
  'keep-report', 'switch-report', 'current-report-link', 'search-results-panel', 'notes-frame', 'packet-frame',
];
const elements = new Map(ids.map(id => [id, new Element(id)]));
let navigation = [];
global.document = {
  activeElement:null,
  getElementById(id) {
    assert.ok(elements.has(id), 'Mock is missing element '+id);
    return elements.get(id);
  },
  createElement() { return new Element(); },
  querySelectorAll() { return navigation; },
};
global.matchMedia = () => ({matches:true});
global.window = {innerHeight:900};
const ui = id => elements.get(id);
const report = (name, year) => ({
  report:'reports/'+name+'/audit.json',
  address:name === 'first' ? '<b>Invented first address</b>' : 'Invented second address',
  subject_taxkey:name === 'first' ? '1111111111' : '2222222222',
  sales_year:year,
  generated_at_utc:'2026-01-02T03:04:05Z',
  report_url:'/files/app/reports/'+name+'/report.html',
  audit_url:'/files/app/reports/'+name+'/audit.json',
});
const first = report('first', 2025);
const second = report('second', 2026);

ui('workspace').hidden = true;
ui('current-report-link').hidden = true;
ui('report-switch').hidden = true;
assert.equal(displayReport(first), true);
assert.equal(ui('workspace').hidden, false);
assert.equal(ui('current-report-link').hidden, false);
assert.equal(ui('search-results-panel').open, false);
assert.equal(ui('report-address').textContent, first.address);
assert.equal(document.activeElement, ui('report-address'));
assert.equal(ui('report-links').children[0].href, first.report_url);

// A new selection must leave the current report, draft and result links intact.
const draft = '{"purpose":"Invented draft 😀 <strong>plain text</strong>"}';
ui('packet-notes-text').value = draft;
const editorLink = new Element();
ui('editor-result').append(editorLink);
const packetLink = new Element();
ui('packet-result').append(packetLink);
const originalLinks = [...ui('report-links').children];
assert.equal(displayReport(second), false);
assert.equal(ui('report-switch').hidden, false);
assert.equal(document.activeElement, ui('keep-report'));
assert.equal(ui('packet-notes-text').value, draft);
assert.equal(ui('report-address').textContent, first.address);
assert.equal(ui('sales-year').value, String(first.sales_year));
assert.deepEqual(ui('report-links').children, originalLinks);
assert.deepEqual(ui('editor-result').children, [editorLink]);
assert.deepEqual(ui('packet-result').children, [packetLink]);
assert.ok(ui('report-switch-target').textContent.includes(second.address));

assert.equal(resolveReportSwitch(false), false);
assert.equal(ui('report-switch').hidden, true);
assert.equal(ui('packet-notes-text').value, draft);
assert.equal(ui('report-address').textContent, first.address);
// A canceled pending selection cannot be opened by a later stray confirmation.
assert.equal(resolveReportSwitch(true), false);
assert.equal(ui('report-address').textContent, first.address);

// Reopening the same saved report is safe even when a draft is present.
assert.equal(displayReport({...first}), true);
assert.equal(ui('report-switch').hidden, true);
assert.equal(ui('packet-notes-text').value, draft);
assert.deepEqual(ui('editor-result').children, [editorLink]);
assert.deepEqual(ui('packet-result').children, [packetLink]);

assert.equal(displayReport(second), false);
assert.equal(resolveReportSwitch(true), true);
assert.equal(ui('report-switch').hidden, true);
assert.equal(ui('packet-notes-text').value, '');
assert.equal(ui('report-address').textContent, second.address);
assert.equal(ui('sales-year').value, String(second.sales_year));
assert.equal(document.activeElement, ui('report-address'));
assert.deepEqual(ui('editor-result').children, []);
assert.deepEqual(ui('packet-result').children, []);

// A selected file receives the same protection; changing reports clears selection.
const selected = {name:'invented-notes.json', size:42};
ui('packet-notes').files = [selected];
assert.equal(displayReport(first), false);
assert.equal(ui('packet-notes').files[0], selected);
assert.equal(ui('report-address').textContent, second.address);
assert.equal(resolveReportSwitch(false), false);
assert.equal(ui('packet-notes').files[0], selected);
assert.equal(displayReport(first), false);
assert.equal(resolveReportSwitch(true), true);
assert.equal(ui('packet-notes').files.length, 0);
assert.equal(ui('report-address').textContent, first.address);

// An open editor is protected even when the parent packet inputs are empty.
ui('notes-frame').setAttribute('src', '/files/app/editors/invented/notes_editor.html');
assert.equal(displayReport(second), false);
assert.equal(resolveReportSwitch(false), false);
assert.ok(ui('notes-frame').getAttribute('src'));
assert.equal(displayReport(second), false);
assert.equal(resolveReportSwitch(true), true);
assert.equal(ui('notes-frame').getAttribute('src'), null);
assert.equal(ui('notes-frame').hidden, true);

// The chapter indicator follows visible sections and does not steal focus.
function chapter(id, top, hidden = false) {
  const section = new Element(id); section.top = top;
  elements.set(id, section);
  const anchor = new Element(); anchor.hidden = hidden;
  anchor.setAttribute('href', '#'+id);
  return anchor;
}
navigation = [chapter('first-chapter', -100), chapter('second-chapter', 30), chapter('hidden-chapter', 40, true)];
const focused = document.activeElement;
updateChapter();
assert.equal(navigation[1].getAttribute('aria-current'), 'location');
assert.equal(navigation[0].getAttribute('aria-current'), null);
assert.equal(navigation[2].getAttribute('aria-current'), null);
assert.equal(document.activeElement, focused);

// A failed confirmed property request must not discard the old editor or notes.
(async()=>{
  navigation=[];
  let selectedProperty=null;
  window.redlineMap={reportTicket:0,openReport(){},showProperty(data){selectedProperty=data;}};
  displayReport(first);
  ui('notes-frame').setAttribute('src','/files/app/editors/invented/notes_editor.html');
  ui('packet-notes-text').value=draft;
  await openMapProperty(second.subject_taxkey);
  assert.equal(ui('report-switch').hidden,false);
  assert.equal(ui('report-address').textContent,first.address);
  assert.equal(selectedProperty,null);
  resolveReportSwitch(false);
  global.fetch=async()=>({ok:false,json:async()=>({error:'invented source failure'})});
  await openMapProperty(second.subject_taxkey,true);
  assert.equal(ui('report-address').textContent,first.address);
  assert.equal(ui('packet-notes-text').value,draft);
  assert.ok(ui('notes-frame').getAttribute('src'));
  assert.equal(selectedProperty,null);
  assert.equal(ui('status').textContent,'invented source failure');
  global.fetch=async()=>({ok:true,json:async()=>({taxkey:second.subject_taxkey})});
  await openMapProperty(second.subject_taxkey,true);
  assert.equal(selectedProperty.taxkey,second.subject_taxkey);
  assert.equal(ui('workspace').hidden,true);
  assert.equal(ui('notes-frame').getAttribute('src'),null);
  assert.equal(ui('packet-notes-text').value,'');
  process.stdout.write('report workflow checks passed\n');
})().catch(error=>{console.error(error);process.exitCode=1;});
