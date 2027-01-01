# Notes import and download checks

Current checkpoint: January 1, 2027. Tests use invented parcels and synthetic observations, never a real homeowner's notes. Earlier dated entries below remain the historical record.

## Native Windows checkpoint

At commit `630cfb1`, headed Chromium 161.0.8219.4 and Edge 159.0.4402.55 each passed twelve scenarios with fifteen actual native Open/Save dialog actions in [run 53207045376](https://github.com/henryrio08/the_red_line/actions/runs/53207045376). This includes selection/cancellation, Unicode paths, BOM/CRLF, keep/replace/repeat, all six invalid-file classes, exact-byte JSON/ZIP saving and rejected-packet preservation. Both saved the same 421-byte notes JSON; all five packet manifest files reconciled and extracted links opened. Edge’s cancelled Save As left only an unfinished browser download, not another completed file.

See [native results and repeat commands](native-windows-dialogs.md). This uses real Windows controls on Windows Server 2025, separately from a person’s Windows 11 workflow or practical packet review. Earlier entries retain their original dated limits.

## Windows browser file-transfer checkpoint

Headless Windows Chromium 161.0.8219.4 and Microsoft Edge 159.0.4402.55 each completed fourteen scenarios on Windows Server 2025 in [run 53201751400](https://github.com/henryrio08/the_red_line/actions/runs/53201751400), commit `e9c12ef`. Actual file controls accepted real UTF-8/BOM/CRLF JSON, preserved text through keep/replace and same-file repeat, and rejected malformed, oversized, wrong-subject/year, excluded-parcel and invalid-UTF-8 files. Empty automated selection retained notes.

Both browsers saved a 438-byte notes JSON and a complete evidence ZIP. Each ZIP's five manifest files, exact original report pair and selected notes bytes reconciled. The extracted packet opened from a Unicode folder and its relative report link worked. Invalid packet notes preserved the prior packet, 390/320-pixel layouts retained text, and cancelling a property switch kept the report/editor. No page errors or attempted external page requests were recorded.

The first run exposed permissive UTF-8 decoding accepting a bad byte as a replacement character. Newly generated editors now reject invalid encoding before JSON parsing; real Blob regression checks and both Windows browsers confirm preservation. Legitimately encoded replacement characters and emoji still work. Prepare a fresh editor after updating code; frozen older HTML retains its embedded script.

These are browser file-input and completed-download results using automated FileChooser handling and download.save_as, not a person clicking native Windows Open/Save dialogs. Native selection/cancellation are covered by the newer headed checkpoint above; personal folder settings and practical review remain separate. [The browser guide](windows-browser-checks.md) records versions, sizes, repeat commands and these limits.


## Confirmed saved-file workflow

A dedicated Chrome tab opened the generated notes editor. A synthetic purpose, dated observation, source reference, emoji and literal markup were entered through the UI. Clicking Download notes JSON produced an actual file in the local Downloads folder, not just a status message. The file parsed as format-version-1 notes for the correct subject/year. Emoji and literal markup survived unchanged.

The saved file then passed the authoritative Python validator and the real packet exporter. The packet ZIP contained exactly the saved notes bytes, and their manifest checksum matched. The summary escaped markup as text and retained the unverified-observation label. After the transfer fixes, a newly generated synthetic editor was checked in Chrome again: its edited form retained the unconfirmed-changes message after requesting the download. That second saved JSON also passed Python validation and exact-byte ZIP/manifest checks. These checks establish Chrome-on-Mac download-to-packet examples; they do not establish that every browser or canceled save dialog succeeds.

## December 25 file-picker limit

The browser automation attachment call also stalled in Chrome. The previous in-app attachment failure was therefore not resolved by changing test browsers. No successful picker import is claimed. Browser-extension file-URL access was not changed automatically. Native-window focus did not provide a reliable isolated picker during this run. The application-level import logic remains separately testable with synthetic File-like objects.

## Code-unit results and fixes

At the December 25 checkpoint, the suite passed 123 tests across nineteen Python modules. Four optional Node-backed test methods run validation and controller checks without a browser. The new transfer driver runs seven named scenarios covering:

- Malformed JSON, rejected file reads, wrong year and excluded-parcel imports; existing tests also reject another subject.
- Acceptance of a valid JSON document padded to exactly 2 MiB and rejection one byte above it before reading.
- Older file reads or errors finishing after a newer selected file.
- A draft restoration taking priority over an earlier pending file read.
- Edits saved as a draft while an earlier file read is still pending.
- A requested download retaining the dirty fingerprint and producing the expected JSON/filename.
- URL creation or click failure preserving text, showing an error, and cleaning up allocated links/URLs.

Four scenarios failed before the controller changes. The fixes invalidate stale reads when restoring/applying replacements, require a choice if the form changed during a file read, keep the unload warning after requesting a download, and handle failed download setup. A requested download cannot prove that a file was saved, so even a successful save leaves edited work's warning active until an explicit draft save or saved-file import establishes the matching copy. These unit checks protect that rule; they do not simulate a native save dialog or prove picker integration.

## Manual repeat checklist

Use a generated editor tied to the same frozen report/subset you will export. Keep synthetic test notes separate from real evidence. On Windows, the generation/export commands are in [the editor guide](notes-editor.md); rebuild an editor after pulling code changes because older generated HTML contains its previous JavaScript.

1. Add a purpose and a dated, referenced observation. Include an emoji and literal `<b>plain text</b>` in a synthetic statement. Click `Check notes`; expect no errors. Download, complete the browser save step, and confirm the actual JSON exists. The form should still show unconfirmed changes. If a save dialog offers Cancel, cancel a separate request and confirm the same warning remains.
2. Save a browser draft, edit the purpose, and select the downloaded file with `Import notes file`. Expect a replacement choice and unchanged edited text. Choose `Keep editing`. Select it again and choose `Replace form`; expect the downloaded purpose and a matching-copy message. Selecting the same file twice should work.
3. Make a local copy of that JSON, change only its subject or selected year, and try opening it. Also try a malformed copy, such as one missing its final brace. Expect a readable rejection and unchanged current notes. Leave the original downloaded file intact.
4. Export the original downloaded file with `build_evidence_packet.py --report ... --notes ...`. Extract the ZIP, open `packet.html`, and confirm unverified notes, literal markup, and working original-report links. `user_notes.json` should match the supplied file exactly; its byte count and SHA-256 should match `manifest.json`. This validates packet ingestion, independently of browser picker behavior.
5. Record browser/OS, date, whether saving/picker loading actually completed, and any failure. Automated race/failure checks complement these observed results. Until a picker completes successfully, keep that item marked unverified.

## December 28 picker follow-up

A fresh local preview loaded successfully after moving the test server from port 8765 to 8766. The test remained limited to invented parcels. Native Chrome focus changed away from the dedicated test tab before a file could be selected, so no successful import is claimed. The isolated in-app browser reached the same file input, but computer use explicitly denied access to Codex's native dialog. No extension permissions were changed and the previously stalled file-attachment method was not repeated. Both temporary test tabs were closed.

The application controller checks still pass separately. Completing the browser picker integration check requires a supported attachment bridge or a person selecting the synthetic file. This is a verification gap, not evidence that users' native pickers fail. Remaining application work continues independently of that gap.

A follow-up decoder check used an actual UTF-8 Blob with a byte-order mark and emoji. The standard file decoder already strips the leading encoding mark; initial and repeated controller imports preserve the expected document. The transfer driver now has eight scenarios. This checks Windows-style UTF-8 input without claiming a Windows OS or native-picker run. UTF-8 JSON remains the recommended portable notes format.

## Resumed check and paste alternative

When the user returned, the handed-off editor still showed its ready message, zero observations, unchanged synthetic edits, and no replacement choice. No import had reached the form; this did not establish whether the JSON had been opened elsewhere. The native selection result remains unverified.

The editor now offers explicit pasted-JSON import through the same bounded decoder/validator/replacement controller. A separate browser workspace used only invented parcels. Checks confirmed keeping edits versus applying a replacement, repeating the same import, and preserving accepted notes after malformed JSON, another subject, another year or an excluded parcel was submitted. Emoji and literal markup remained text, with no markup nodes created.

An actual in-app browser download was saved and then matched against a packet built through the app's new pasted-text input. The packet's `user_notes.json` matched the 520-byte download exactly; ZIP bytes and the manifest identity reconciled. A later invalid packet paste retained the previous report/packet links and created no additional completed packet. The new text/file transport checks also cover conflicting inputs and the exact 2 MiB boundary. The local suite now has 156 tests, including five optional Node-backed methods. These results confirm the text alternative without representing it as native-picker proof.
