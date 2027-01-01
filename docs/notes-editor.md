# Evidence notes editor

A local browser form creates the existing evidence-packet notes JSON. It belongs to one checked report, selected sales year, and displayed comparison set (or explicit subset). Subject/year are fixed context rather than editable claims. The editor changes supplied notes only; it does not alter city facts, comparison ranks, condition status, or the original report/audit.

## Local workflow

Build an editor from a completed report pair. Open the generated HTML directly or through the existing local report server. Add observations with a parcel, real nonfuture date, time context, reference, and statement; add a purpose and questions. Import an existing notes JSON or start with empty notes. Download the validated JSON and pass it to `build_evidence_packet.py --notes PATH`.

The page is self-contained, with no external scripts, network submission, attachment ingestion, or reference fetching. Imported strings are data, not HTML or instructions. The existing Python notes validator remains authoritative when exporting a packet; browser checks use the same field contract and limits.

## Writing in the editor

Choose `Start writing notes` near the top to jump straight to the purpose field, or use the five section shortcuts. `Import existing notes` leads to the file/paste controls after the writing and save sections. The fixed subject, year and reference report stay visible as context.

Observation rows group parcel, date and time context before the longer source reference and statement. Field hints explain the evidence to retain. Purpose, references, observations and questions show character counts that follow the validator's trimmed Unicode character rules. An emoji counts as one character; leading/trailing whitespace does not count. Over-limit text stays intact and is flagged for correction. Counts update without rebuilding the active field or moving the cursor. An unfinished browser draft can still keep over-limit text within the existing document-size bound.

Empty observation/question sections are optional. Once you add a row, complete its required fields or remove it before downloading. The keeping-work area separates the portable JSON copy from an optional copy in this browser. After keeping current work or accepting an import/draft replacement, keyboard focus returns to the purpose field.

Generate a new editor to get the updated layout and script. Previously generated editor HTML keeps its embedded version. New editors still keep exact reference copies of the frozen report/audit; changing the editor design does not change that evidence.

## Keeping work

A JSON download is the portable saved copy. A download request cannot prove that the user completed the browser's save step. The UI must state that distinction. Optional browser drafts are saved/restored only by explicit actions and scoped to the frozen report identity and included parcel set. Storage may be unavailable or differ between browsers, addresses, and local-file pages; download/import is the portable workflow.

Invalid imports and failed storage operations must preserve the current form. Replacing edited work with an import or saved draft requires an in-page choice. Edited work receives an unload warning until it matches an imported copy or an explicitly saved browser draft. Requesting a download keeps that warning active because the page cannot confirm a completed save. Removing an observation/question is an explicit form action; no source records are deleted.

## Context and provenance

Copy the exact original report HTML/JSON alongside the editor for reference. The editor must not fetch a new year or silently accept notes for another subject or excluded parcel. Supplied dates/references remain unverified. The packet keeps their original notes bytes when explicitly supplied and continues to label them separately from recorded evidence.

## Windows commands

From the repository folder after pulling, with a completed report pair:

```powershell
.\.venv\Scripts\python.exe src\build_notes_editor.py --report .\reports\property_0730430000_sales_2026.json
```

Open the generated `notes_editor.html` path. It works as a self-contained page; the adjacent original HTML/JSON are reference copies. For a subset, repeat `--comparison-taxkey` for displayed parcels, then use the same subset options when exporting the packet. `--notes PATH` optionally preloads valid notes. Editors get new timestamped directories and never overwrite older ones.

Use `Add observation` and `Add question` to create rows; remove buttons delete only that form row. Dates must be real and no later than today's UTC date for packet download. Choose the time context explicitly. References remain text. Browser validation and Python use the same field names, time contexts, character/list limits and trimming rules. Emoji count as Unicode characters rather than two JavaScript string units.

Click `Download notes JSON` after validation, complete the browser's save step, and move the file into a local ignored notes folder if desired. The default name is `notes_TAXKEY_sales_YEAR.json`. Then run:

```powershell
.\.venv\Scripts\python.exe src\build_evidence_packet.py --report .\reports\property_0730430000_sales_2026.json --notes .\data\raw\evidence_notes\notes_0730430000_sales_2026.json
```

The editor does not generate the ZIP or update source records. Python revalidates notes and the frozen report when creating the packet. The editor's source/year are fixed; imported notes must match that subject/year and its included parcel choices. Draft keys additionally depend on the exact report bytes, so drafts do not silently transfer to a changed report.

## Drafts and imports

`Save browser draft` can retain unfinished fields and over-limit text for later correction, within a 2 MiB document cap. Download/import requires complete packet-valid notes and the same size cap. Real but future draft dates can be kept for correction; they cannot pass packet validation. Drafts are stored in a context-labeled envelope, not submitted or imported automatically. `Restore browser draft` offers a replacement choice if the current form has unkept edits. `Delete browser draft` removes only that context's browser copy and leaves current form text unchanged.

The editor cannot confirm a browser save dialog completed. A download request therefore leaves edited work's unload warning active, even when the browser successfully saves the file. Check the saved JSON; explicitly saving a browser draft or importing the saved JSON establishes the matching copy tracked by this page. A failed download setup leaves the form intact and shows an error. Browser storage may be blocked or cleared, especially across addresses/browsers/local-file pages. Failed storage/import operations preserve current form text. This is a single-editor workflow; simultaneous tabs sharing one context can overwrite the same explicitly saved browser draft, so keep JSON copies.

While a file is being read, newer file selections and draft restoration invalidate older reads. If you edit the form during the read, the incoming document needs a replacement choice even if you saved those newer edits as a draft. Neither a slow file nor a stale error can silently replace newer work.

## Verification

The complete suite passes 273 tests across 37 Python test modules. Optional Node-backed checks across the editor and app cover Python/browser validation agreement across 30 documents, seven incomplete/invalid draft documents, isolated controller state preservation/download JSON through the real packet exporter, ten transfer edge-case scenarios, rendered field counts/guidance/focus and app report switching. Those scenarios include unreadable/malformed/wrong-context/oversized files, asynchronous replacement races, unconfirmed saves, and download setup failures/cleanup. These run no browser or network operations. The editor itself requires a modern JavaScript-enabled browser and Python for generation/export, not Node or additional packages.

Browser checks using invented records covered adding/removing observations/questions, partial draft save/restore/delete, keeping edits versus replacing, required-field errors, a valid download request, and no page overflow at 390 pixels. No console warnings/errors were captured. A clean real-subject editor was opened without synthetic notes. On December 25 an actual Chrome-on-Mac download was found on disk, validated in Python, and preserved byte for byte in a packet ZIP. Those older browser attachment attempts stalled. The newer [Windows Chromium/Edge runs](windows-browser-checks.md) now verify real HTML file controls, keep/replace/repeat/rejection and completed JSON/ZIP downloads. Native OS dialog clicks and desktop local-file storage behavior remain separate observations. Windows/Linux code checks are recorded in [release status](release-status.md). See [transfer results and the manual checklist](notes-transfer-checks.md).


## Paste instead of selecting a file

The file control is now labeled `Import notes file`. Opening a JSON document in another app does not import it here. Expand `Or paste notes JSON`, paste the complete document into `Notes JSON text`, and click `Import pasted JSON`. This uses the same size/context/schema checks and replacement choice as file import. Invalid text preserves the current form. Simply pasting without clicking does not apply it. Rebuild previously generated editors to obtain these controls.

In the main app, `Or paste notes JSON for the packet` accepts the complete notes document directly. Choose a file or pasted text, using one input only. A selected file keeps its exact bytes; pasted text becomes a new UTF-8 notes file. Both are validated by Python and labeled unverified in the packet. Clear both controls with `Clear notes inputs`. Opening a different report asks before clearing selected/pasted notes, and reopening the same frozen report preserves them. Browser checks confirmed paste preservation/replacement/rejection, an actual JSON download, and a pasted packet whose 520-byte notes matched that download exactly. This does not establish native picker selection.


The latest Mac browser pass used a separate invented-report workspace. It verified Unicode/over-limit counts without truncation, adding a complete observation/question, validation, explicit draft save/restore, paste keep/replace/reject choices and focus, and no page overflow at 390 or 320 pixels. The mobile writing shortcut appeared around 400 pixels from the top and focused its section heading. A download request was observed, but the browser event wait stalled and no matching new saved file was found in Downloads; this pass does not add a completed-save or native-picker claim. Earlier saved Chrome/packet evidence remains recorded above. A clean real-subject editor was left open with zero supplied observations/questions, and invented notes never entered the real price history or a real-subject packet.


## Strict file decoding and optional Windows browser checks

Newly prepared editors reject invalid UTF-8 bytes before parsing notes JSON. A UTF-8 BOM, CRLF, emoji and a valid Unicode replacement character remain supported. Pasted JSON uses the same byte decoder. Invalid encoding follows the existing rejection path and preserves current notes; older generated editor files retain their embedded script. Prepare a new editor after pulling this fix.

[The Windows browser guide](windows-browser-checks.md) explains the fourteen headless scenarios per channel. The separate [native guide](native-windows-dialogs.md) records twelve passed headed scenarios per channel with actual Windows Open/Save selection and cancellation. A person’s Windows 11 settings and practical packet review remain separate from both recorded Windows Server runs.

To obtain the new embedded decoder safely, save/copy existing notes first, reload the workspace, reopen the same frozen report and prepare a new editor. Reimport the kept notes there. Opening an older generated editor HTML file retains its original script.
