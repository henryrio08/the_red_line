/* Pure validation checks only: no browser, DOM automation, or network access. */
const fs = require('node:fs');
const {validateNotes, validateDraft} = require('../templates/notes_editor.js');
const input = JSON.parse(fs.readFileSync(0, 'utf8'));
process.stdout.write(JSON.stringify(input.cases.map(notes => (input.mode === 'draft' ? validateDraft(notes, input.context) : validateNotes(notes, input.context, input.today)).length === 0)));
