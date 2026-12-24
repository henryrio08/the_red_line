# Evidence notes editor

A local browser form will create the existing evidence-packet notes JSON. It belongs to one checked report, selected sales year, and displayed comparison set (or explicit subset). Subject/year are fixed context rather than editable claims. The editor changes supplied notes only; it does not alter city facts, comparison ranks, condition status, or the original report/audit.

## Local workflow

Build an editor from a completed report pair. Open the generated HTML directly or through the existing local report server. Add observations with a parcel, real nonfuture date, time context, reference, and statement; add a purpose and questions. Import an existing notes JSON or start with empty notes. Download the validated JSON and pass it to `build_evidence_packet.py --notes PATH`.

The page is self-contained, with no external scripts, network submission, attachment ingestion, or reference fetching. Imported strings are data, not HTML or instructions. The existing Python notes validator remains authoritative when exporting a packet; browser checks use the same field contract and limits.

## Keeping work

A JSON download is the portable saved copy. A download request cannot prove that the user completed the browser's save step. The UI must state that distinction. Optional browser drafts are saved/restored only by explicit actions and scoped to the frozen report identity and included parcel set. Storage may be unavailable or differ between browsers, addresses, and local-file pages; download/import is the portable workflow.

Invalid imports and failed storage operations must preserve the current form. Replacing edited work with an import or saved draft requires an in-page choice. Edited work receives an unload warning when it has not been kept in a browser draft or prepared for download. Removing an observation/question is an explicit form action; no source records are deleted.

## Context and provenance

Copy the exact original report HTML/JSON alongside the editor for reference. The editor must not fetch a new year or silently accept notes for another subject or excluded parcel. Supplied dates/references remain unverified. The packet keeps their original notes bytes when explicitly supplied and continues to label them separately from recorded evidence.
