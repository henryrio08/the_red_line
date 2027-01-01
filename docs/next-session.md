# Resume here

The lending map, property snapshots, address lookup, history cards, and physical comparison homes with separate 2024/2025/2026 periods are implemented. Read the [learning guide](learning-guide.md) for architecture and practice changes, then the [file-by-file walkthrough](file-guide.md) beside the code. The [product vision](product-vision.md) records the anti-redlining purpose.

## Finish the local beta

Candidate `v0.1.0-beta.1` is tagged at tested commit `bf898af`; all 272 tests passed on Windows/Linux. Use [the beta checklist](beta-checklist.md) as the fixed release scope. New feature work is on hold. The real HTTP/CLI release checks cover startup, missing sources, report/editor/ZIP bytes and failure preservation. Windows Chromium/Edge checks now pass fourteen headless scenarios and twelve headed native scenarios per channel, including actual Open/Save dialogs and completed chosen-path downloads. A person’s Windows 11 workflow and practical packet review remain explicit gates. See [the native record](native-windows-dialogs.md). Start using the app with [the Windows quickstart](quickstart.md).

## Start with the local app

**Map workspace checkpoint:** 273 local tests pass across 37 modules. Final property-finder code passed Windows/Linux CI; results are recorded in release status. The interactive parcel map is now the main screen. Select an address-labeled outline, search an address/exact parcel ID, or expand Browse this area. Locate previews loaded outlines while keeping the report/notes open; Select uses the protected property switch. The selected home keeps an address label/halo and return control. Browse this area marks selected/preview rows, links hover/focus to outlines and can jump to a filtered or later-page selected row. See [the finder guide](property-finder.md), then build evidence in the adjacent panel. History folds; shortcuts reach comparisons, notes and packet tools. Notes and summaries open beside the map, and an open editor activates the keep/switch choice. Optional historical/lending overlays preserve their separate meanings. Main-map libraries are local. Saved enclosing areas survive restart with dates; nearby pans/zoom-ins reuse prepared coverage without HTTP. Unchanged parcel paths stay in place, while new/expired areas use one background city worker. See [map reliability](parcel-map-reliability.md) for cooldowns, retention and the isolated outage preview. See [the app guide](local-app.md#map-browsing-and-context-layers) and [release status](release-status.md).

**Notes-editor checkpoint:** newly prepared editors now match the field-guide design, with a direct writing shortcut, grouped observation fields, Unicode-aware counts and clearer draft/download controls. Keep/replace choices return focus to the form. Generate a fresh editor to get the new embedded script; older editors remain intact. See [the editor guide](notes-editor.md#writing-in-the-editor).

**Report and packet checkpoint:** new reports now have a field-guide section index and print-complete detail sections. Packet comparisons pair each physical fact with its signed difference. Build a new report to see the current design; frozen older files retain their original bytes. The [packet guide](evidence-packet.md#reading-and-printing) explains the reading/print flow.

**Monthly-download checkpoint:** the public historical XML route is now verified. November's 75 MB file supplied 899 city-containing returns; the real app accumulated 900 groups from three source hashes. [The Windows guide](monthly-prices.md) covers the new streaming importer and optional browser helper. The helper waits for operator agreement acceptance and takes one month per run; its full Mac/Chrome command run now passes, including archived source identity and replay without duplicate observations. Start the app with the local intake flag to accumulate each new selected snapshot, and wait for it to appear before importing a different month. The vendor API is a separate credentialed interface; no anonymous endpoint was invented.

Updated January 1, 2027. From the repository folder in Windows PowerShell:

```powershell
git pull --ff-only
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe src\serve.py
```

Open [the local workspace](http://127.0.0.1:8767/). Its source controls can obtain missing city snapshots, then you can search, build/reopen a report, prepare map context, open a notes editor and export a packet. Add `--check-updates-hours 24` at startup for optional publisher checks while the server runs. Old reports and packets remain frozen. Read [the full app guide](local-app.md) and [release status](release-status.md).

The current local suite has 273 tests across 37 modules. The final monthly code/guide checkpoint passed Windows/Linux CI, as recorded in [release status](release-status.md). The downloader also passed a full live Mac/Chrome command run. Windows native-browser and file-picker proof remain separate from code tests. The Mac browser path covered search-to-packet, saved reports, map preparation, source/rate refresh and a 390-pixel layout. Native picker automation is still blocked separately, as recorded in [the transfer log](notes-transfer-checks.md).

## Reproduce the separate lending map

On Windows, run from the project folder containing `README.md`, `src`, and `data`:

```powershell
git pull --ff-only
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe src\prepare_hmda.py
.\.venv\Scripts\python.exe src\summarize_tracts.py
.\.venv\Scripts\python.exe src\download_boundaries.py
.\.venv\Scripts\python.exe src\join_boundaries.py
.\.venv\Scripts\python.exe src\build_map.py
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
Start-Process .\reports\lending_map_2024.html
```

Keep the local raw file named `data/raw/hmda_2024_milwaukee.csv`. The data, virtual environment, and generated reports are excluded from Git, so each computer needs its own copies. Requirements now include Folium for the map and certifi for verified HTTPS downloads. No API keys are needed for this stage. Internet access downloads the boundaries and loads map libraries; the browser report is not fully offline.

Expected reference results:

- 31,163 raw records and 99 columns.
- 7,783 decisions in the full cohort, with 712 denials (9.15%).
- 7,782 decisions with usable tract identifiers and one unlocated decision.
- All 295 observed tract IDs match among 302 Census 2020 polygons; none are unmatched.
- The map displays 174 tract rates and separately labels 121 low-count tracts and 7 without eligible decisions reported.

## Run the new property workflow

After pulling and installing requirements on Windows:

```powershell
.\.venv\Scripts\python.exe src\download_properties.py mprop
.\.venv\Scripts\python.exe src\download_properties.py sales_2024
.\.venv\Scripts\python.exe src\property_lookup.py --address "W VILLA AV"
.\.venv\Scripts\python.exe src\property_lookup.py --taxkey "0730430000"
Start-Process .\reports\property_0730430000.html
```

The taxkey is a checked example; choose another from your address results when reviewing another property. Search lists candidates in the terminal. A report includes recorded property facts, assessment year, 2024 sales, physical comparison candidates, source dates, and an accompanying audit. It does not estimate value. The current full suite has 273 tests.

Expected property reference: 159,950 MPROP records, 5,690 sales rows, and five sales rows without a current parcel match. Snapshots are local and ignored, so download them separately on Windows. Downloads reuse a checked cache unless `--refresh` is supplied; refreshing retains earlier snapshots. Read the [source audit](property-data.md) for incomplete fields and coverage.

## Prepare neighborhood history

Install the updated requirements first; they now include Shapely and pyproj. With the property/sales snapshots available, run:

```powershell
.\.venv\Scripts\python.exe src\download_history.py --taxkey "3610133100"
.\.venv\Scripts\python.exe src\property_lookup.py --taxkey "3610133100"
Start-Process .\reports\property_3610133100.html
```

This example has a complete overlap with archived D5 and shows four cards, including its reviewed local excerpt. Repeat both commands with `0730430000` to check the outside-coverage case: three cards, with no assigned grade or D5 excerpt. Prepared geometry is local and ignored, so each computer obtains its own snapshots. Default runs reuse verified caches; `--refresh` retains previous versions. Unprepared geography is clearly labeled in the report instead of being treated as outside the map.

The report's JSON now includes historical source audits, curated-content identity, geographic status, all area shares, uncovered land, and method details. Read [history source/method notes](history-data.md). Match by parcel geometry; the older tract field is still not used for the 2020 lending map. Digitized historical boundaries are approximate, and source geometry timestamps can be older than retrieval.

## Inspect comparison homes

Rebuild `0730430000` using the property-lookup command above. It displays six city-wide physical matches from 759 eligible other parcels (777 eligible sale rows). The subject's own two sale rows are excluded. Expand the selection rules to inspect the 5,690-row accounting, and open a candidate's sale details to distinguish sale-file finished area from MPROP building area. The JSON contains the complete ranked pool and alternative eligible sales.

`3610133100` is a commercial parcel and correctly shows an unsupported comparison state while retaining its facts/history. The current cohort supports one-unit residential subjects with complete matching fields. It does not fill gaps using condos or multi-unit properties, and it does not automatically widen empty searches. Read [the method](comparison-method.md).

To experiment, copy `content/comparison_rules.json` to a separate local file, change an allowed numeric window or display limit, and run:

```powershell
.\.venv\Scripts\python.exe src\property_lookup.py --taxkey "0730430000" --comparison-rules "path\to\your-rules.json" --output-dir reports\comparison-experiment
```

The resolved settings and rule-file checksum accompany that report. A display-limit change should leave the full eligible pool unchanged; a window change should alter eligibility and its recorded exclusions. Location/condition, renovations, style, and the gap between later physical records and historical sale dates remain explicit review limits. Prices are not adjusted into an estimate of current or fair value.

Next: review an exported packet with attributable dated condition evidence, while expanding individually sourced area histories. Automatic sales refresh, current neighborhood mortgage quotes, valuation modeling, and hosting remain later work.

## Select newer sales

Keep the original 2024 baseline available. Run either newer year explicitly:

```powershell
.\.venv\Scripts\python.exe src\download_properties.py sales_2025
.\.venv\Scripts\python.exe src\download_properties.py sales_2026
.\.venv\Scripts\python.exe src\property_lookup.py --taxkey "0730430000" --sales-year 2026
Start-Process .\reports\property_0730430000_sales_2026.html
```

For 2025, change both the selected year and output filename. On the December 23 reference snapshots, the subject has six displayed candidates from 755 eligible parcels in 2025 (773 sale rows) and 575 in 2026 (585 sale rows). Its own matching sales are absent from these selected files; that does not establish no transfer occurred.

2026 is partial: latest nonfuture date October 25, no November rows, and one future-dated December 30 entry. The original date remains in the raw CSV and coverage audit, but does not become an accepted event or eligible comparison. The cutoff is the snapshot's retrieval date. `--refresh` downloads another immutable snapshot; a normal rerun reuses its checked cache. Read [the newer-sales audit](newer-sales.md) for schema changes and date rules.

JSON format version 2 uses `sales` and `sales_period` instead of the old fixed `sales_2024` event array. Annual source keys match the selected year; all comparison settings, input hashes, row outcomes, and full candidate pools remain available. Browser checks verified separate period labels, coverage text, rule details, and a 390-pixel layout without page overflow. Code, tests, and documentation are pushed; Windows downloads and execution still happen on your computer.

## Inspect location and condition

After the selected-year property/sales snapshots are available:

```powershell
.\.venv\Scripts\python.exe src\prepare_comparison_locations.py --taxkey "0730430000" --sales-year 2026
.\.venv\Scripts\python.exe src\property_lookup.py --taxkey "0730430000" --sales-year 2026
Start-Process .\reports\property_0730430000_sales_2026.html
```

Preparation obtains the subject plus the displayed comparison parcels, using exact taxkeys. It reuses geometry already prepared for history; no historical archive is needed for this step. Use the same `--sales-year` and `--comparison-rules` settings when preparing and building. If rules change which homes are displayed, prepare again for that set. A normal preparation reuses checked caches; `--refresh` retains older versions. Each query is saved independently, so a later failure can leave earlier valid caches available.

The report shows approximate straight-line distances without changing physical ranks, sale/current record disagreements, explicit unverified condition, and a checklist for evidence still needed. Source geometry dates may be much older than retrieval dates and are shown separately. A centroid is not a building entrance or route. The later notes editor now supports dated observations and saved notes; those remain unverified statements separate from source facts.

Reference 2026 results: all six distances are available, ranging approximately 4.50–13.51 miles. Two displayed homes have one disagreement each between recorded sale/current fields. The third ranked example records two full baths in the sale file and one in MPROP. These are questions to investigate, not proof of renovation or an error in either source. Every subject/candidate still has condition marked not established. All 2024/2025/2026 comparison counts and order remain unchanged.

All 200 tests pass. Browser checks covered expanded record/source details, the checklist, source/retrieval dates, and no page overflow at 390 pixels. Execution was on the development Mac; the commands above are your Windows step. Read [the review notes](location-condition.md) and [file explanations](file-guide.md).

## Build the evidence packet

After pulling the code and rebuilding the selected-year property report:

```powershell
.\.venv\Scripts\python.exe src\property_lookup.py --taxkey "0730430000" --sales-year 2026
.\.venv\Scripts\python.exe src\build_evidence_packet.py --report .\reports\property_0730430000_sales_2026.json
$packet = Get-ChildItem .\reports\evidence_packets -Directory -Filter "evidence_0730430000_sales_2026_*" | Sort-Object Name | Select-Object -Last 1
Start-Process (Join-Path $packet.FullName "packet.html")
```

The command also prints the exact `packet.zip` path. Each successful export gets a new versioned directory; old packets and original property reports are untouched. Extract the ZIP before opening its links. The summary has dedicated print styles; use the browser's Print / Save as PDF. There is no automatic PDF-generation dependency.

Default packets include all displayed comparisons. A focused subset can repeat `--comparison-taxkey` with displayed IDs; the exporter keeps original rank and lists omitted displayed keys. The original HTML/JSON stays in the bundle, including the full comparison pool, rule settings, source identities and row accounting. All three annual reference packets and the unsupported commercial subject export successfully. A one-home 2026 subset retains physical rank three and lists all five omissions.

Optional dated notes require the [notes schema](evidence-packet.md). Copy `content/evidence_notes.example.json` to ignored `data/raw/evidence_notes/`, update its subject/year, and pass `--notes PATH` only when those notes should enter the packet. Supplied statements and references remain unverified; URLs/attachments are not opened. Notes cannot change source facts, physical ranking, or condition status.

All 200 tests pass. Browser checks verified coverage, comparisons, history, sources, relative supporting-file links, subset disclosure, and no page overflow at 390 pixels. ZIP extraction and file identities are checked in tests. Code/explanations are pushed; ignored reports/notes remain local to each computer. Next, review a real packet with attributable dated observations and refine the evidence questions/layout from that experience.

## Use the notes editor

From a checked report, run:

```powershell
.\.venv\Scripts\python.exe src\build_notes_editor.py --report .\reports\property_0730430000_sales_2026.json
$editor = Get-ChildItem .\reports\notes_editors -Directory -Filter "notes_0730430000_sales_2026_*" | Sort-Object Name | Select-Object -Last 1
Start-Process (Join-Path $editor.FullName "notes_editor.html")
```

The builder prints the exact HTML path as well. The form uses your real subject/year, with choices for the subject and displayed comparisons. Rebuild older generated editors to obtain the paste-import controls. Add purpose, dated referenced observations, and questions. `Check notes` explains missing or invalid fields. `Download notes JSON` prepares the existing packet format; finish the browser's save step and keep the file. `Import notes file` selects existing valid notes; `Or paste notes JSON` accepts the complete document directly. Edited work gets a replacement choice.

You can explicitly save/restore/delete a browser draft. Drafts can contain unfinished fields and are never loaded automatically. Their key depends on the frozen report and included parcel set. A new report, subset, browser/address, or local-file location may not expose the same draft. Keep portable JSON copies. Notes and references remain unverified and are not submitted or opened automatically.

After saving the downloaded file under ignored local data, export it:

```powershell
.\.venv\Scripts\python.exe src\build_evidence_packet.py --report .\reports\property_0730430000_sales_2026.json --notes .\data\raw\evidence_notes\notes_0730430000_sales_2026.json
```

Use matching subset options on both builders. `--notes PATH` on the editor builder optionally preloads an existing valid file. Rebuild the editor after pulling: each generated HTML embeds the browser code from its creation time. Download requests retain the edit warning because the page cannot confirm saving; check the JSON, then explicitly save a browser draft or import the saved copy to establish matching kept work.

All 200 tests pass; Node is optional for five JavaScript-backed checks, not required for the app. Browser checks covered editing, partial drafts, replacement choices, validation messages, download-request status and a 390-pixel layout. December 25 Chrome-on-Mac downloads were found on disk and passed Python validation, exact-byte packet export and manifest checks. File-picker attachment automation still stalled, so successful browser import remains unverified. Transfer regressions now protect delayed reads, newer saved edits, the size boundary, failed setup/cleanup, and unconfirmed-download state. Read [the full editor guide](notes-editor.md) and [transfer results/manual checklist](notes-transfer-checks.md). Windows execution remains a local check on your computer.

## How we are working

- The assistant may write application code and continue across files as requested.
- Work file by file and save explanations of what each file does, how it works, and why it is needed in `docs/file-guide.md`.
- Keep `docs/learning-guide.md` current and review it against all finished code when the expanded baseline is complete, so the user can study and make changes independently.
- Keep setup instructions, the plan, and this checkpoint aligned with actual completed work.
- Commit completed steps with short, casual, lowercase messages. Push after every two or three commits.


## Inspect historical local mortgage rates

The app now has a separate 2024 Milwaukee County rate table. Keep `data/raw/hmda_2024_milwaukee.csv` locally, then click `Build 2024 local-rate summary`, or run:

```powershell
.\.venv\Scripts\python.exe src\local_mortgage_rates.py
```

The fixed product and counts are in [the historical-rate guide](historical-local-rates.md). The reference file retains 4,380 reported rates: county mean 6.705%, median 6.625%, with 96 of 287 observed tracts meeting the twenty-rate threshold. The 191 low-count estimates remain absent. These are 2024 product-specific results, not current quotes or borrower-risk-adjusted comparisons. Raw input changes require a rebuild; generated audits stay local and versioned. The server accepts optional `--hmda-file` and `--local-rates-dir` paths for explicit local configuration.


## Daily transfer watch checkpoint

The app now has **Watch recent property transfers** with a saved address/parcel filter and **Refresh transfer source**. Its daily MPROP selection includes latest conveyance dates/types, no owner fields or prices. The real acquisition checked 159,950 parcels and displayed accepted observations through December 2026; a browser refresh reconciled all rows unchanged. Anomalies and exact timestamps are recorded in [the transfer guide](live-transfers.md). Table dates show months only. Optional 24-hour publisher checks now include transfers; old reports remain frozen.

After pulling on Windows, use the refresh button or `.\.venv\Scripts\python.exe src\download_properties.py conveyances`. Filtering uses the saved acquisition only. Complete priced event ingestion remains a separate source contract; do not relabel these observations as verified live sales.


## Public state-price import checkpoint

A supported current-price source has been found: DOR public search → selected returns → Generate Report → XML Report. The owner approved its disclaimer for research. We downloaded two actual single-return reports and the public export schema, and implemented an independent selected-data importer/view. This is a manual route; no public anonymous API, automatic state downloader or full amendment ledger has been established.

On Windows, use `src\import_retr.py --input "PATH-TO-YOUR-DOWNLOAD.xml" --scope "DESCRIBE-YOUR-SELECTION"`, then **Read imported prices** under **Recent reported sale prices**. The displayed amount is for the whole return, not each parcel. CSV can omit additional parcels, so it is unsupported. Defaults keep owner-bearing XML where you downloaded it and write only selected owner-free data under ignored `reports/app/state_sales/`. Read [the Windows guide](retr-prices.md), [the source/date conflict record](sale-price-sources.md) and the updated function walkthrough. All 184 local checks pass across twenty-nine modules. The next source milestone is permitted repeatable automatic acquisition with amendment identity and measured publication behavior.


## Automatic local state-price intake

The server now supports `--state-price-inbox "$env:USERPROFILE\Downloads"` in Windows PowerShell. Keep it running; completed public XML exports are validated after two stable scans, accumulated and reflected in the page automatically. Existing manual data seeds the history. Duplicates/replays do not create new observations; partial exports do not delete omitted groups; conflicting variants stay visible with no selected current price. Remote state downloading is still unverified and is not part of this worker.

The real app accumulated the two checked public exports. A separate browser check proved new files, error preservation/recovery and an unresolved conflict without page reload, manual import or refresh actions. All 200 tests pass across twenty-nine modules. Read [automatic intake](automatic-prices.md) and the complete learning/file guides. The source-access boundary remains: supported authorized remote acquisition is needed for fully unattended new downloads. No agreement acceptance, provider outreach, paid service or credential was automated.
