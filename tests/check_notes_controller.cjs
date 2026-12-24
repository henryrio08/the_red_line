/* Isolated controller-unit checks. These fake DOM/storage objects are not a browser. */
const fs = require('node:fs');
const assert = require('node:assert/strict');
const {NotesEditor} = require('../templates/notes_editor.js');
const input = JSON.parse(fs.readFileSync(0, 'utf8'));
const nodes = new Map();
let downloaded = null, requestedName = null;
global.document = {
  getElementById(id) { if (!nodes.has(id)) nodes.set(id, {hidden:true, textContent:'', focus(){}}); return nodes.get(id); },
  createElement() { return {href:'', download:'', click(){requestedName=this.download;}, remove(){}}; },
  body:{append(){}},
};
const storage = new Map();
let failStorage = false;
global.window = {setTimeout(){}, localStorage:{
  getItem(key){return storage.get(key) ?? null;},
  setItem(key,value){if(failStorage) throw new Error('invented storage failure'); storage.set(key,value);},
  removeItem(key){storage.delete(key);},
}};
global.URL = {createObjectURL(blob){downloaded=blob;return 'blob:unit-test';},revokeObjectURL(){}};
function editor(notes) {
  const value = Object.create(NotesEditor.prototype);
  Object.assign(value, {context:input.context,notes:structuredClone(notes),kept:JSON.stringify(notes),keptKind:'initial',pending:null,importTicket:0,
    showErrors(errors){this.validationErrors=errors;return errors.length===0;},
    changed(){},render(){},refreshDraftButtons(){},say(message){this.lastMessage=message;}});
  return value;
}
(async () => {
  const value=editor(input.notes);
  value.notes.purpose='Unkept current edits';
  const before=JSON.stringify(value.notes);
  const invalid={...input.notes,subject_taxkey:'9999999999'};
  await value.importNotes({name:'wrong.json',size:100,text:async()=>JSON.stringify(invalid)});
  assert.equal(JSON.stringify(value.notes),before);
  assert.match(value.lastMessage,/rejected/);
  await value.importNotes({name:'valid.json',size:100,text:async()=>JSON.stringify(input.notes)});
  assert.equal(JSON.stringify(value.notes),before);
  assert.ok(value.pending);
  value.applyReplacement(value.pending.notes,value.pending.label,value.pending.kind);
  assert.deepEqual(value.notes,input.notes);
  value.notes.observations[0].reference='';
  value.notes.observations[0].time_context='';
  value.notes.observations[0].observed_on='';
  value.saveDraft();
  assert.equal(value.keptKind,'draft');
  assert.ok(storage.has(input.context.storage_key));
  value.notes.purpose='Changed after saving';
  const edited=JSON.stringify(value.notes);
  failStorage=true;
  value.saveDraft();
  assert.equal(JSON.stringify(value.notes),edited);
  assert.ok(value.isDirty());
  assert.match(value.lastMessage,/could not be saved/);
  failStorage=false;
  value.restoreDraft();
  assert.ok(value.pending);
  value.applyReplacement(value.pending.notes,value.pending.label,value.pending.kind);
  assert.equal(value.keptKind,'draft');
  value.deleteDraft();
  assert.ok(value.isDirty());
  const complete=editor(input.notes);
  complete.downloadNotes();
  assert.ok(downloaded instanceof Blob);
  const actual=JSON.parse(await downloaded.text());
  assert.deepEqual(actual,input.notes);
  assert.equal(requestedName,input.context.download_filename);
  assert.match(complete.lastMessage,/Download requested/);
  process.stdout.write(JSON.stringify({download:actual,filename:requestedName,checks:'passed'}));
})().catch(error=>{process.stderr.write(String(error.stack));process.exitCode=1;});
