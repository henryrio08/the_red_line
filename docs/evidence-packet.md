# Evidence packet

The packet assembles one completed local property report into a focused, printable summary and a portable ZIP. It supports informed review of recorded facts and unanswered questions. It does not submit a complaint, request a valuation decision, estimate fair value, or establish individual discrimination.

## Export contract

Consume the generated format-version-2 report JSON together with its matching HTML. Verify the HTML checksum and consistency of parcel IDs, selected year, source identities, comparison accounting, and the displayed review set before export. Use that frozen report; exporting never downloads data, refreshes geometry, or recalculates a different cohort. Checksums identify bytes and detect mismatches, not publisher authenticity.

By default include every displayed physical comparison, preserving physical order. An explicit subset may include only displayed parcels. Record included and omitted taxkeys and keep the complete original report/audit so the selection remains inspectable. Missing comparisons, unavailable geometry, unresolved condition, partial sales coverage, future source anomalies, and mixed/unmapped history retain their labels.

The summary contains subject facts and recorded assessment year, selected-year subject sales, comparison prices/dates and physical differences, approximate location distances, sale/current record questions, scoped history, open evidence questions, and source/retrieval dates. Historical credits and licensing travel with the packet. No price adjustment or inferred condition score is introduced.

## Reading and printing

New reports and packet summaries share the field-guide layout: serif headings, a section index and ruled evidence. Use the section links to jump between recorded facts, comparisons, history, observations, questions and sources. Comparison summaries pair six recorded physical facts with their signed differences; an exact match is labeled `same`. Original physical rank and explicit subset omissions stay visible.

The full property report keeps deeper record checks, repeat sales and selection accounting in expandable sections on screen. Its print layout uses the same escaped evidence in static print sections, so these details are included even when the screen sections are collapsed. The packet summary is static throughout. Wide tables receive keyboard focus and can scroll sideways; print layouts wrap the table contents to the page. Before sharing a PDF, review its page breaks in your browser's preview and keep the supporting audit with it.

Build a new report from address search to get the current report design, then export a packet from that report. Reopening a frozen report keeps its earlier design. A new packet can use the current summary design while copying an older supporting report exactly; it does not rewrite that original evidence.

## Optional notes

A separate local JSON file may supply a purpose, dated observations, source references, and additional questions. Every observation must name the subject or an included comparison, its observation date and time context, and a source/document reference. Treat notes as user-supplied and unverified. Date/context labels do not establish that an observation reflects sale-era condition. References remain text; the exporter does not fetch URLs, read attachments, follow document instructions, or validate claims.

Start from `content/evidence_notes.example.json` and save a private working copy under ignored `data/raw/evidence_notes/`. Only explicitly supplied notes enter the export. The original notes bytes and their identity accompany a packet when used. A [local browser notes editor](notes-editor.md) now creates this same JSON format. There is no automatic submission.

## Portable outputs

Each successful export publishes a new versioned directory under ignored `reports/evidence_packets/`, preserving previous packets. It contains `packet.html`, the exact original report HTML and JSON, a file manifest, reading instructions, optional original notes, and `packet.zip`. The ZIP contains the same files except itself. Relative links work after extraction; the packet uses no remote fonts/scripts and opens offline. Browser Print / Save as PDF prints the summary. Existing external source links still require internet to visit.

The completed directory is published only after validation, rendering, copying, and archive verification succeed. A failed export leaves prior packets untouched. The full comparison pool remains in the source audit even when the summary includes a smaller displayed subset.

## Run on Windows

Use the project interpreter after rebuilding the desired property report:

```powershell
.\.venv\Scripts\python.exe src\build_evidence_packet.py --report .\reports\property_0730430000_sales_2026.json
```

Use the 2025 filename for that year, or `property_0730430000.json` for the default 2024 report. The exporter prints both output paths. Open `packet.html` in the completed directory; use the browser's Print / Save as PDF for a PDF copy. PDF generation is not automated. `packet.zip` travels with the complete original report/audit and instructions. Extract it before opening links.

For a displayed subset, repeat the option for each included parcel:

```powershell
.\.venv\Scripts\python.exe src\build_evidence_packet.py --report .\reports\property_0730430000_sales_2026.json --comparison-taxkey "1230768000"
```

This reference parcel is physical rank three in the current reference 2026 report; it remains rank three in the one-home packet. Other displayed keys are listed as omitted. An undisplayed parcel, duplicate choice, missing report pair, inconsistent year/source/resource ID, mismatched audit, or invalid notes stops the export.

## Notes schema

Copy the tracked example to a local working file, set the actual subject/year, and pass it with `--notes .\data\raw\evidence_notes\review.json`. Its exact required top-level fields are `format_version` (1), `subject_taxkey`, `sales_year`, `purpose`, `observations`, and `questions`. Empty observation/question lists are allowed. Purpose is nonempty and limited to 1,000 characters; questions allow up to 25 nonempty strings of at most 1,000 characters each.

Each observation has exactly these fields:

| Field | Meaning |
| --- | --- |
| `taxkey` | Exact ten-digit subject or included-comparison parcel ID. Notes for omitted/undisplayed parcels are rejected. |
| `observed_on` | A real, nonfuture `YYYY-MM-DD` date supplied by the author. |
| `time_context` | `at_sale`, `current`, or `other`; this is the author's context label, not an app verification. |
| `reference` | Nonempty source URL or document/page reference, at most 1,000 characters. It stays text and is not opened. |
| `statement` | Nonempty supplied observation, at most 4,000 characters. |

At most 50 observations are accepted. Keep current observations distinct from sale-era condition. A supplied date or reference does not verify the statement. There is no attachment ingestion or automatic correction of city records. The exact notes file is copied as `user_notes.json` and included in the manifest/ZIP only when `--notes` is used.

## Reading the files

The manifest identifies the original report HTML/JSON, packet summary, reading instructions, and optional notes using byte lengths and SHA-256 identities. It also records the selected year, included/omitted comparison keys, source-input identities, notes status and template identity. Its file list excludes `manifest.json` and `packet.zip`. The archive contains the manifest and all other packet files except itself. The complete audit retains raw selected source values and the entire ranked pool; bulk raw city/geometry files are not included.

Only explicitly supplied observations are copied. The original property report's bytes stay unchanged; packet-specific checklist wording clarifies that supplied notes remain unverified. Historical archive retrieval and curated-context check dates remain distinct from map year, event dates, property-source modification, and packet preparation time.

## Verification

All 218 local tests pass across thirty-one modules. Real reference exports succeeded for 2024, 2025, 2026 and the commercial subject. All six selected 2026 comparisons and the one-home subset preserve their ranks and full supporting audit. Browser checks covered the full-report relative link, explicit subset omissions, coverage/history/source labels, and no page overflow at 390 pixels. Archive extraction, exact copied bytes, manifest identities, escaped notes, and preservation of old packets on validation/render/archive failure are checked automatically. The latest Mac browser checks covered the new report/packet layouts at desktop and 390 pixels, the 320-pixel report and subset summary, comparison disclosures, heading focus and the packet's relative full-report link. New semantic checks cover resolved section links, named table regions, identical screen/print evidence bodies and rendering without input mutation. Windows/Linux code checks are recorded in [release status](release-status.md); native browser/PDF layout remains a separate review.
