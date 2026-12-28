/* Pure file/text transport checks; no browser, DOM, network or filesystem mutation. */
const fs = require('node:fs');
const assert = require('node:assert/strict');
const {notesSource, notesBytes} = require('../templates/app.js');
const input = JSON.parse(fs.readFileSync(0, 'utf8'));

(async () => {
  assert.equal(notesSource(null, ''), null);
  assert.equal(notesSource(null, ' \n\t'), null);
  const raw = '\ufeff' + JSON.stringify(input.notes, null, 2) + '\r\n';
  const file = new Blob([raw], {type:'application/json'});
  assert.equal(notesSource(file, ''), file);
  assert.throws(() => notesSource(file, JSON.stringify(input.notes)), /clear the other/);
  const original = await notesBytes(notesSource(file, ''));
  assert.deepEqual(Buffer.from(original, 'base64'), Buffer.from(raw, 'utf8'));
  const pasted = JSON.stringify({...input.notes,purpose:'Pasted Unicode notes 😀 <b>text</b>'}, null, 2) + '\n';
  const encoded = await notesBytes(notesSource(null, pasted));
  assert.equal(Buffer.from(encoded, 'base64').toString('utf8'), pasted);
  const exact = new Blob([' '.repeat(2*1024*1024)]);
  assert.equal(Buffer.from(await notesBytes(exact), 'base64').length, 2*1024*1024);
  await assert.rejects(() => notesBytes(notesSource(null, 'x'.repeat(2*1024*1024+1))), /at most 2 MiB/);
  process.stdout.write(JSON.stringify({file_base64:original,file_text:raw,pasted_base64:encoded,pasted_text:pasted}));
})().catch(error => { process.stderr.write(String(error.stack)); process.exitCode=1; });
