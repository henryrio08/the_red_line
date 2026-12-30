/* Rendered editor checks with an invented DOM; no browser, real notes or storage. */
const fs = require('node:fs');
const assert = require('node:assert/strict');
// Import before document exists, so the generated page's startup code does not run.
const {NotesEditor} = require('../templates/notes_editor.js');
const input = JSON.parse(fs.readFileSync(0, 'utf8'));

class Element {
  constructor(tag) {
    this.tagName = tag.toUpperCase();
    this.attributes = new Map();
    this.children = [];
    this.parentNode = null;
    this.listeners = new Map();
    this.value = '';
    this.hidden = false;
    this.disabled = false;
    this._text = '';
    this.classList = {
      contains: name => this.className.split(/\s+/).includes(name),
      toggle: (name, force) => {
        const names = new Set(this.className.split(/\s+/).filter(Boolean));
        const include = force === undefined ? !names.has(name) : force;
        if (include) names.add(name); else names.delete(name);
        this.className = [...names].join(' ');
        return include;
      },
    };
  }
  set id(value) { this.setAttribute('id', value); }
  get id() { return this.getAttribute('id') || ''; }
  set className(value) { this.setAttribute('class', value); }
  get className() { return this.getAttribute('class') || ''; }
  set textContent(value) { this.replaceChildren(); this._text = String(value); }
  get textContent() { return this._text + this.children.map(child => child.textContent).join(''); }
  set innerHTML(value) { throw new Error('Supplied notes must not enter innerHTML'); }
  setAttribute(name, value) { this.attributes.set(name, String(value)); }
  getAttribute(name) { return this.attributes.get(name) ?? null; }
  removeAttribute(name) { this.attributes.delete(name); }
  append(...nodes) {
    for (const node of nodes) {
      if (node.parentNode) node.remove();
      node.parentNode = this;
      this.children.push(node);
    }
  }
  replaceChildren(...nodes) {
    this.children.forEach(node => { node.parentNode = null; });
    this.children = [];
    this._text = '';
    this.append(...nodes);
  }
  remove() {
    if (this.parentNode) this.parentNode.children = this.parentNode.children.filter(node => node !== this);
    this.parentNode = null;
  }
  addEventListener(type, callback) {
    if (!this.listeners.has(type)) this.listeners.set(type, []);
    this.listeners.get(type).push(callback);
  }
  emit(type) {
    const event = {type, target:this, preventDefault() {}};
    for (const callback of this.listeners.get(type) || []) callback(event);
  }
  click() { if (!this.disabled) { this.focus(); this.emit('click'); } }
  focus() { document.activeElement = this; }
  scrollIntoView() {}
}

const all = (root = document.body) => [root, ...root.children.flatMap(child => all(child))];
global.document = {
  body:new Element('body'),
  activeElement:null,
  createElement: tag => new Element(tag),
  getElementById: id => all().find(node => node.id === id) || null,
};
const ids = ['status', 'errors', 'save-state', 'purpose', 'purpose-count', 'purpose-hint',
  'observations', 'questions', 'observation-count', 'question-count', 'add-observation', 'add-question',
  'check-notes', 'download-notes', 'import-notes', 'pasted-notes', 'import-pasted-notes', 'save-draft',
  'restore-draft', 'delete-draft', 'draft-state', 'replacement', 'replacement-label', 'replace-form', 'keep-editing'];
for (const id of ids) {
  const node = new Element(id === 'purpose' ? 'textarea' : 'div');
  node.id = id;
  document.body.append(node);
}
const ui = id => {
  const node = document.getElementById(id);
  assert.ok(node, 'Missing rendered element: '+id);
  return node;
};
ui('replacement').hidden = true;
const storage = new Map(), events = new Map();
global.window = {
  addEventListener(type, callback) { events.set(type, callback); },
  localStorage:{getItem:key => storage.get(key) ?? null, setItem:(key, value) => storage.set(key, value), removeItem:key => storage.delete(key)},
};
const initial = {...structuredClone(input.notes), observations:[], questions:[]};
const context = {...structuredClone(input.context), initial_notes:initial};
const originalContext = structuredClone(context);
const editor = new NotesEditor(context);
assert.deepEqual(editor.notes, initial);
assert.deepEqual(context, originalContext);
assert.ok(all(ui('observations')).some(node => node.classList.contains('empty-state')));
assert.ok(all(ui('questions')).some(node => node.classList.contains('empty-state')));

function type(id, value) {
  ui(id).value = value;
  ui(id).emit('input');
}
function counter(id) {
  return Number(ui(id+'-count').textContent.replaceAll(',', '').match(/\d+/)?.[0]);
}
function removeButton(parent, text) {
  const button = all(ui(parent)).find(node => node.tagName === 'BUTTON' && node.textContent === text);
  assert.ok(button, 'Missing removal action: '+text);
  button.click();
}
function assertDescriptions() {
  const fields = all().filter(node => ['INPUT', 'TEXTAREA', 'SELECT'].includes(node.tagName) &&
    (node.id.startsWith('observation-') || node.id.startsWith('question-')));
  assert.ok(fields.length);
  for (const field of fields) {
    const references = (field.getAttribute('aria-describedby') || '').split(/\s+/).filter(Boolean);
    // The date's label already states its complete UTC rule; other fields have hints/counts.
    if (!field.id.endsWith('-observed_on')) assert.ok(references.length, 'Field needs useful guidance: '+field.id);
    for (const id of references) assert.ok(ui(id).textContent.trim(), 'Empty field guidance: '+id);
  }
  const actualIds = all().map(node => node.id).filter(Boolean);
  assert.equal(new Set(actualIds).size, actualIds.length, 'Rendered IDs must remain unique');
}

// The counter follows shared validation's trimmed Unicode codepoints, preserving raw text.
const paddedEmoji = ' \t😀\n ';
const purposeField = ui('purpose');
purposeField.focus();
type('purpose', paddedEmoji);
assert.equal(counter('purpose'), 1);
assert.equal(editor.notes.purpose, paddedEmoji);
assert.equal(ui('purpose'), purposeField);
assert.equal(document.activeElement, purposeField, 'Counter updates must not move field focus');
const overlong = '😀'.repeat(context.schema.limits.purpose + 1);
type('purpose', overlong);
assert.equal(counter('purpose'), context.schema.limits.purpose + 1);
assert.equal(ui('purpose').getAttribute('aria-invalid'), 'true');
assert.ok(ui('purpose-count').classList.contains('over-limit'));
assert.equal(editor.notes.purpose, overlong);
assert.equal(ui('purpose').value, overlong);
assert.equal(ui('purpose').getAttribute('maxlength'), null);
type('purpose', 'A review question');
assert.equal(ui('purpose').getAttribute('aria-invalid'), null);
assert.equal(ui('purpose-count').classList.contains('over-limit'), false);

ui('add-observation').click();
assert.equal(editor.notes.observations.length, 1);
assert.equal(document.activeElement.id, 'observation-0-observed_on');
assert.equal(all(ui('observations')).some(node => node.classList.contains('empty-state')), false);
assertDescriptions();
type('observation-0-reference', paddedEmoji);
assert.equal(counter('observation-0-reference'), 1);
const statementField = ui('observation-0-statement');
statementField.focus();
type('observation-0-statement', '😀'.repeat(context.schema.limits.statement + 1));
assert.equal(counter('observation-0-statement'), context.schema.limits.statement + 1);
assert.equal(ui('observation-0-statement').getAttribute('aria-invalid'), 'true');
assert.equal(editor.notes.observations[0].statement.length, (context.schema.limits.statement + 1)*2);
assert.equal(ui('observation-0-statement'), statementField);
assert.equal(document.activeElement, statementField);
type('observation-0-statement', 'First observation');
assert.equal(ui('observation-0-statement').getAttribute('aria-invalid'), null);
ui('add-observation').click();
type('observation-1-statement', 'Second observation survives renumbering');
removeButton('observations', 'Remove observation 1');
assert.equal(editor.notes.observations.length, 1);
assert.equal(ui('observation-0-statement').value, 'Second observation survives renumbering');
assert.equal(document.getElementById('observation-1-statement'), null);
assert.equal(document.activeElement.id, 'add-observation');
assertDescriptions();

ui('add-question').click();
assert.equal(document.activeElement.id, 'question-0');
type('question-0', paddedEmoji);
assert.equal(counter('question-0'), 1);
ui('add-question').click();
type('question-1', 'Second question survives renumbering');
removeButton('questions', 'Remove question 1');
assert.equal(ui('question-0').value, 'Second question survives renumbering');
assert.equal(document.getElementById('question-1'), null);
assert.equal(document.activeElement.id, 'add-question');
const current = structuredClone(editor.notes);
editor.render();
assert.deepEqual(editor.notes, current, 'Rendering must not rewrite user evidence');
assert.deepEqual(context, originalContext);

// A canceled or accepted replacement leaves focus on the visible working form.
editor.proposeReplacement(input.notes, 'Invented import', 'import');
assert.ok(editor.pending);
assert.equal(document.activeElement.id, 'keep-editing');
ui('keep-editing').click();
assert.equal(editor.pending, null);
assert.equal(ui('replacement').hidden, true);
assert.deepEqual(editor.notes, current);
assert.equal(document.activeElement.id, 'purpose');
editor.proposeReplacement(input.notes, 'Invented import', 'import');
ui('replace-form').click();
assert.deepEqual(editor.notes, input.notes);
assert.equal(editor.keptKind, 'import');
assert.equal(document.activeElement.id, 'purpose');
assert.equal(ui('replacement').hidden, true);
assert.equal(editor.isDirty(), false);
editor.saveDraft();
assert.equal(editor.keptKind, 'draft');
assert.equal(editor.isDirty(), false);
assert.ok(storage.has(context.storage_key));
assert.match(ui('save-state').textContent, /draft/i);
assert.ok(events.has('beforeunload'));
process.stdout.write(JSON.stringify({checks:'passed'}));
