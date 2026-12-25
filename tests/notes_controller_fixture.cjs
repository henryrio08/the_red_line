/* Test-only in-memory DOM/storage/download doubles. No browser or network operations. */
const {NotesEditor} = require('../templates/notes_editor.js');
function createHarness(context) {
  const nodes = new Map(), storage = new Map();
  const capture = {downloaded:null, requestedName:null, failStorage:false, failCreateURL:false, failClick:false, removed:0, timers:[], revoked:[]};
  global.document = {
    getElementById(id) { if (!nodes.has(id)) nodes.set(id, {hidden:true,textContent:'',focus(){}}); return nodes.get(id); },
    createElement() { return {href:'',download:'',click(){if(capture.failClick) throw new Error('invented download failure');capture.requestedName=this.download;},remove(){capture.removed++;}}; },
    body:{append(){}},
  };
  global.window = {setTimeout(callback){capture.timers.push(callback);},localStorage:{
    getItem(key){return storage.get(key) ?? null;},
    setItem(key,value){if(capture.failStorage) throw new Error('invented storage failure');storage.set(key,value);},
    removeItem(key){storage.delete(key);},
  }};
  global.URL = {createObjectURL(blob){if(capture.failCreateURL) throw new Error('invented URL failure');capture.downloaded=blob;return 'blob:unit-test';},revokeObjectURL(url){capture.revoked.push(url);}};
  function editor(notes) {
    const value=Object.create(NotesEditor.prototype);
    Object.assign(value,{context,notes:structuredClone(notes),kept:JSON.stringify(notes),keptKind:'initial',pending:null,importTicket:0,
      showErrors(errors){this.validationErrors=errors;return errors.length===0;},
      changed(){},render(){},refreshDraftButtons(){},say(message){this.lastMessage=message;}});
    return value;
  }
  return {editor,storage,capture,nodes};
}
module.exports={createHarness};
