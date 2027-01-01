/* Transfer edge cases exercised against the actual controller, using isolated in-memory doubles. */
const fs=require('node:fs');
const assert=require('node:assert/strict');
const {createHarness}=require('./notes_controller_fixture.cjs');
const input=JSON.parse(fs.readFileSync(0,'utf8'));
const {editor,capture}=createHarness(input.context);
const file=(raw,name='notes.json')=>({name,size:new TextEncoder().encode(raw).length,arrayBuffer:async()=>new TextEncoder().encode(raw).buffer});
const deferred=()=>{let resolve,reject;const promise=new Promise((yes,no)=>{resolve=yes;reject=no;});return {promise,resolve,reject};};
const edited=()=>{const value=editor(input.notes);value.notes.purpose='Current edited work';return value;};
const cases={
  async pasted_json(){
    const incoming={...input.notes,purpose:'Pasted notes 😀 <b>plain text</b>'};
    const value=edited(),before=JSON.stringify(value.notes),kept=value.kept;
    await value.importPasted('\ufeff'+JSON.stringify(incoming));
    assert.equal(JSON.stringify(value.notes),before);assert.equal(value.kept,kept);
    assert.deepEqual(value.pending.notes,incoming);assert.equal(value.pending.label,'Imported pasted JSON');
    value.applyReplacement(value.pending.notes,value.pending.label,value.pending.kind);
    assert.deepEqual(value.notes,incoming);
    await value.importPasted(JSON.stringify(incoming));assert.deepEqual(value.notes,incoming);assert.equal(value.pending,null);
    for(const raw of ['{bad',JSON.stringify({...incoming,subject_taxkey:'9999999999'}),' '.repeat(2*1024*1024+1)]){
      await value.importPasted(raw);assert.deepEqual(value.notes,incoming);assert.match(value.lastMessage,/rejected/);
    }
    const late=deferred(),pending=value.importNotes({name:'slow.json',size:100,arrayBuffer:async()=>new TextEncoder().encode(await late.promise).buffer});
    await value.importPasted(JSON.stringify(incoming));late.resolve(JSON.stringify({...incoming,purpose:'Stale file'}));await pending;
    assert.deepEqual(value.notes,incoming);
  },
  async utf8_file(){
    const expected={...input.notes,purpose:'Windows UTF-8 notes 😀'};
    const incoming=new Blob(['\ufeff'+JSON.stringify(expected)],{type:'application/json'});
    Object.defineProperty(incoming,'name',{value:'windows-utf8-notes.json'});
    const value=editor(input.notes);await value.importNotes(incoming);
    assert.deepEqual(value.notes,expected);assert.equal(value.keptKind,'import');
    await value.importNotes(incoming);assert.deepEqual(value.notes,expected);
  },
  async invalid_utf8_file(){
    const raw=JSON.stringify({...input.notes,purpose:'INVALID_BYTE_HERE'});
    const parts=raw.split('INVALID_BYTE_HERE');
    const incoming=new Blob([parts[0],new Uint8Array([255]),parts[1]],{type:'application/json'});
    Object.defineProperty(incoming,'name',{value:'invalid-utf8.json'});
    const value=edited(),before=JSON.stringify(value.notes),kept=value.kept;
    await value.importNotes(incoming);
    assert.equal(JSON.stringify(value.notes),before);assert.equal(value.kept,kept);
    assert.equal(value.pending,null);assert.match(value.lastMessage,/rejected/);
    const valid={...input.notes,purpose:'Valid UTF-8 replacement character \ufffd and emoji 😀'};
    const good=new Blob([JSON.stringify(valid)]);Object.defineProperty(good,'name',{value:'valid-utf8.json'});
    const accepted=editor(input.notes);await accepted.importNotes(good);assert.deepEqual(accepted.notes,valid);
  },
  async read_errors(){
    for(const incoming of [file('{bad'),{name:'unreadable.json',size:10,arrayBuffer:async()=>{throw new Error('invented read failure');}},
      file(JSON.stringify({...input.notes,sales_year:2025})),file(JSON.stringify({...input.notes,observations:[{...input.notes.observations[0],taxkey:'9999999999'}]}))]){
      const value=edited(),before=JSON.stringify(value.notes),kept=value.kept;
      await value.importNotes(incoming);
      assert.equal(JSON.stringify(value.notes),before);assert.equal(value.kept,kept);assert.equal(value.pending,null);assert.match(value.lastMessage,/rejected/);
    }
  },
  async size_boundary(){
    const base=JSON.stringify(input.notes),limit=2*1024*1024;
    const raw=base+' '.repeat(limit-new TextEncoder().encode(base).length);
    const value=editor(input.notes);await value.importNotes(file(raw));assert.deepEqual(value.notes,input.notes);
    let read=false;const tooBig=file(raw+' ');tooBig.arrayBuffer=async()=>{read=true;return new TextEncoder().encode(raw+' ').buffer;};
    const next=edited();await next.importNotes(tooBig);assert.equal(read,false);assert.equal(next.notes.purpose,'Current edited work');assert.match(next.lastMessage,/rejected/);
  },
  async stale_import(){
    const value=editor(input.notes),old=deferred();
    const pending=value.importNotes({name:'old.json',size:100,arrayBuffer:async()=>new TextEncoder().encode(await old.promise).buffer});
    const newer={...input.notes,purpose:'Latest selected file'};
    await value.importNotes(file(JSON.stringify(newer)));
    old.resolve(JSON.stringify({...input.notes,purpose:'Late old file'}));await pending;
    assert.equal(value.notes.purpose,'Latest selected file');
    const failure=deferred(),waiting=value.importNotes({name:'old-broken.json',size:100,arrayBuffer:async()=>new TextEncoder().encode(await failure.promise).buffer});
    await value.importNotes(file(JSON.stringify(newer)));failure.reject(new Error('old read failed'));await waiting;
    assert.equal(value.notes.purpose,'Latest selected file');assert.match(value.lastMessage,/loaded/);
  },
  async restore_cancels(){
    const value=editor(input.notes);value.saveDraft();
    const late=deferred(),pending=value.importNotes({name:'late.json',size:100,arrayBuffer:async()=>new TextEncoder().encode(await late.promise).buffer});
    value.notes.purpose='Changed after read started';value.restoreDraft();
    late.resolve(JSON.stringify({...input.notes,purpose:'Late import must not overwrite restored draft'}));await pending;
    assert.equal(value.notes.purpose,'Changed after read started');assert.equal(value.pending.kind,'draft');
    value.applyReplacement(value.pending.notes,value.pending.label,value.pending.kind);
    assert.deepEqual(value.notes,input.notes);assert.equal(value.keptKind,'draft');
  },
  async edits_kept_during_read(){
    const value=editor(input.notes),late=deferred();
    const pending=value.importNotes({name:'slow.json',size:100,arrayBuffer:async()=>new TextEncoder().encode(await late.promise).buffer});
    value.notes.purpose='Newer work now kept as a draft';value.saveDraft();
    late.resolve(JSON.stringify({...input.notes,purpose:'Earlier import'}));await pending;
    assert.equal(value.notes.purpose,'Newer work now kept as a draft');assert.ok(value.pending);
  },
  async download_preserves(){
    const value=edited(),before=JSON.stringify(value.notes),kept=value.kept;
    value.downloadNotes();
    assert.deepEqual(JSON.parse(await capture.downloaded.text()),JSON.parse(before));
    assert.equal(value.kept,kept);assert.ok(value.isDirty());assert.equal(capture.requestedName,input.context.download_filename);
    capture.timers.forEach(run=>run());assert.deepEqual(capture.revoked,['blob:unit-test']);assert.equal(capture.removed,1);
  },
  async download_failures(){
    for(const failure of ['failCreateURL','failClick']){
      capture[failure]=true;const value=edited(),before=JSON.stringify(value.notes),kept=value.kept;
      const removed=capture.removed,timers=capture.timers.length,revoked=capture.revoked.length;
      value.downloadNotes();assert.equal(JSON.stringify(value.notes),before);assert.equal(value.kept,kept);assert.ok(value.isDirty());
      assert.ok(value.validationErrors.length);assert.match(value.lastMessage,/could not/);
      const allocated=failure==='failClick';assert.equal(capture.removed-removed,allocated?1:0);
      const cleanup=capture.timers.slice(timers);assert.equal(cleanup.length,allocated?1:0);cleanup.forEach(run=>run());
      assert.equal(capture.revoked.length-revoked,allocated?1:0);capture[failure]=false;
    }
  },
};
(async()=>{await cases[input.scenario]();process.stdout.write(JSON.stringify({scenario:input.scenario,result:'passed'}));})().catch(error=>{process.stderr.write(String(error.stack));process.exitCode=1;});
