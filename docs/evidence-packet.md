# Evidence packet

The packet assembles one completed local property report into a focused, printable summary and a portable ZIP. It supports informed review of recorded facts and unanswered questions. It does not submit a complaint, request a valuation decision, estimate fair value, or establish individual discrimination.

## Export contract

Consume the generated format-version-2 report JSON together with its matching HTML. Verify the HTML checksum and consistency of parcel IDs, selected year, source identities, comparison accounting, and the displayed review set before export. Use that frozen report; exporting never downloads data, refreshes geometry, or recalculates a different cohort. Checksums identify bytes and detect mismatches, not publisher authenticity.

By default include every displayed physical comparison, preserving physical order. An explicit subset may include only displayed parcels. Record included and omitted taxkeys and keep the complete original report/audit so the selection remains inspectable. Missing comparisons, unavailable geometry, unresolved condition, partial sales coverage, future source anomalies, and mixed/unmapped history retain their labels.

The summary contains subject facts and recorded assessment year, selected-year subject sales, comparison prices/dates and physical differences, approximate location distances, sale/current record questions, scoped history, open evidence questions, and source/retrieval dates. Historical credits and licensing travel with the packet. No price adjustment or inferred condition score is introduced.

## Optional notes

A separate local JSON file may supply a purpose, dated observations, source references, and additional questions. Every observation must name the subject or an included comparison, its observation date and time context, and a source/document reference. Treat notes as user-supplied and unverified. Date/context labels do not establish that an observation reflects sale-era condition. References remain text; the exporter does not fetch URLs, read attachments, follow document instructions, or validate claims.

Start from `content/evidence_notes.example.json` and save a private working copy under ignored `data/raw/evidence_notes/`. Only explicitly supplied notes enter the export. The original notes bytes and their identity accompany a packet when used. There is no browser note editor or automatic submission.

## Portable outputs

Each successful export publishes a new versioned directory under ignored `reports/evidence_packets/`, preserving previous packets. It contains `packet.html`, the exact original report HTML and JSON, a file manifest, reading instructions, optional original notes, and `packet.zip`. The ZIP contains the same files except itself. Relative links work after extraction; the packet uses no remote fonts/scripts and opens offline. Browser Print / Save as PDF prints the summary. Existing external source links still require internet to visit.

The completed directory is published only after validation, rendering, copying, and archive verification succeed. A failed export leaves prior packets untouched. The full comparison pool remains in the source audit even when the summary includes a smaller displayed subset.
