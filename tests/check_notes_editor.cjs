/* Pure validation checks only: no browser, DOM automation, or network access. */
const fs = require('node:fs');
const {validateNotes} = require('../templates/notes_editor.js');
const input = JSON.parse(fs.readFileSync(0, 'utf8'));
process.stdout.write(JSON.stringify(input.cases.map(notes => validateNotes(notes, input.context, input.today).length === 0)));
