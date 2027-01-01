# Run the local property-evidence app

Updated January 1, 2027. The local app opens on an interactive parcel map with an adjacent property/evidence panel. It connects address search, frozen property/history/comparison reports, map preparation, embedded notes editors and summaries, evidence ZIPs, source changes and mortgage context. It uses the existing Python environment and a modern browser. No account, database, API key, `.env` or Node installation is required to run it.

## Windows start

From the repository folder containing `README.md`:

```powershell
git pull --ff-only
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe src\serve.py
```

Create the environment only if you do not already have it. Keep the server terminal open. In a browser, open [the local app](http://127.0.0.1:8767/). Each computer runs its own server and keeps its own ignored data. The address points to the computer where you open it, not the development Mac. Stop the server with Ctrl+C. `--port 8768` selects another port if 8767 is occupied.

On macOS/Linux:

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python src/serve.py
```

## First use and complete workflow

1. Open **Sources & data** to inspect the source cards. If missing, choose `City property records` under the download/compare control, then download the annual sales source you intend to use. Downloads use only the pinned public resources, omit owner/mailing fields, and preserve checked immutable snapshots. Network access is needed for publisher requests.
2. Select an address-labeled parcel outline, search an address or full ten-digit parcel ID, or expand **Browse this area**. **Locate** previews a loaded outline without replacing the report/notes; **Select** chooses its exact parcel. Common written address words work in city-wide search; the nearby filter searches its displayed labels. Read [the property finder guide](property-finder.md) for examples and coverage limits. The panel shows checked property facts and a disclosure containing sourced area-history cards. Choose a sales year, then **Build evidence report**. Search preserves shared-address ambiguity and returns at most twenty matches. Reports use one explicit year; missing data never falls back to another year.
3. Open the property report/audit. For an address without prepared map context, use `Prepare map context and rebuild`. This obtains/reuses the historical archive and exact subject/displayed-comparison parcel shapes, then keeps a separate report. Unmapped, ambiguous and missing cases stay distinct. The original report is retained.
4. Prepare the notes editor; it opens in the side panel, with a separate-tab link available too. Selecting Prepare again keeps that editor rather than replacing its form. Download validated notes JSON there, or use its `Or paste notes JSON` import for an existing complete document. Real file-input imports and completed downloads pass in Windows Chromium/Edge automation; actual native Open/Save selection and cancellation also pass in the [separate headed Windows check](native-windows-dialogs.md). You can still export a packet without notes.
5. Optionally select the downloaded notes in the workspace or expand `Or paste notes JSON for the packet` and paste the complete document, then build the packet. Use one notes input only. Python validates the subject/year/included parcels. File selection retains original file bytes; pasted text is saved as a new UTF-8 notes file. Invalid notes do not replace the report or previous packets. Open the summary or download/extract the ZIP before using its relative links. Browser Print / Save as PDF prints the summary.
6. Reopen one of the ten most recent checked reports after reloading the app. These retain their original source versions; refresh/build actions never silently update them. If a different report or property is opened while notes are selected/pasted or an editor is open, choose whether to keep the current workspace or switch. Save editor notes or copy pasted text first. A failed property load preserves the current workspace; a successful confirmed switch clears temporary inputs and closes the editor. Copy pasted text first if you want to keep it. Reopening the same report preserves its inputs and result links. Saved notes files and reports stay intact.

HMDA raw data and map generation are a separate analytical branch. They are not prerequisites for the property app. The CLI commands in the README remain available for custom comparison subsets, alternate output folders, source review and reproducing individual steps.

The selected home retains a permanent address label and a white halo around its red outline. Its toolbar control returns to that location and indicates when the label is off screen or unavailable. The nearby browser keeps a selected-home summary even when its row is filtered, on another page or outside loaded candidates. **Show selected in list** clears the local filter and focuses its row; **Return to selected home** clears a preview and recenters without refreshing frozen facts. Hover/focus links visible nearby rows to their loaded outlines. See [selected-home guidance](property-finder.md#recognize-the-selected-home).

The map prepares a small checked cushion around the screen for nearby pans/zoom-ins, and keeps unchanged parcel paths in place. Check outlines requests an explicit update. The map stays beside the independently scrolling panel on desktop; phones stack the map above it. The top navigation reaches search, evidence and source tools. Evidence shortcuts reach comparisons, notes and the packet form. Historical text folds so report tools remain close at hand. **Locate comparison parcel** highlights a comparison in purple without changing the selected report or notes; **Return to selected property** returns to its red outline. Wide tables retain keyboard scrolling. Notes in the editor are not attached to packets automatically: download the JSON, then select or paste it into the packet form.

Newly prepared notes editors also use the field-guide layout. Choose `Start writing notes` to jump to the form; character counts and hints support each observation, and the save area distinguishes a portable JSON file from a browser draft. Prepare a new editor to get these changes; older editor HTML keeps its embedded version. Read [the editor guide](notes-editor.md).

New property reports and evidence summaries now use the same field-guide design, with section shortcuts, clearer physical facts and source tables. Build a new report from search to use the new report template; reopening an older report preserves its original appearance. New packet summaries copy that original report/audit exactly. Printing a new property report includes its record checks, repeat sales and selection rules even when the screen disclosures are closed. See [packet reading and printing](evidence-packet.md#reading-and-printing).


## Map browsing and context layers

The main map uses locally included Leaflet 1.9.4 assets; no account, key, tile provider or street basemap is configured. Live parcel requests go only to the pinned Milwaukee city service. At close zoom the server first checks the source count, then validates a complete response of at most 500 shapes. Wide/dense views ask you to zoom. ArcGIS envelope candidates outside the exact geographic window are checked and explicitly filtered; the response retains source, displayed and outside counts. If a public request times out, previously loaded shapes stay at their recorded locations and the status labels the new view potentially incomplete. Use **Retry parcel outlines** without reloading your report or editor. Nearby outlines are browsing data and are not saved as report evidence. A separate ignored cache reuses checked enclosing areas for 15 minutes, can show dated saved views up to seven days old and retains at most twelve bounded windows. Source checks run in one background browsing worker; failures have a shared cooldown. Read [the reliability guide](parcel-map-reliability.md) for limits, cancellation and an isolated outage test. Selecting an exact key uses the existing checked parcel-cache workflow. Missing geometry leaves recorded facts available.

The optional 1937 layer uses the checked local Mapping Inequality archive, with attribution/license shown. The 2024 outcome layer uses checked local Census/HMDA outputs and display rates only; gray low-count and white no-decision areas are distinct. These overlays do not assign a historical grade or lending rate to a selected property. Prepare historical context through a report; prepare lending outputs with the separate pipeline. Missing/invalid context is labeled instead of fetched or inferred silently. Frozen report facts remain distinct from current browsing geometry.

## Updates and rate context

`Download and compare` saves a new source snapshot and a full change audit. Property revisions match exact parcel keys. Sales revisions compare API row IDs within one pinned annual resource; IDs may be reassigned when the publisher replaces a file. Added rows do not establish a sale today, and removed rows do not by themselves establish a reversed transaction. Event dates, publication/modification dates and retrieval times remain separate.

Optional publisher checks run only while the server is running:

```powershell
.\.venv\Scripts\python.exe src\serve.py --check-updates-hours 24
```

The first check runs at startup, then every 24 hours. MPROP property facts, the separate daily conveyance selection and the pinned active 2026 sales resource are checked against catalog modification times before redownloading changed sources. Previously future-dated sales/transfers are retrieved again when their cutoff advances. The national weekly benchmark is also checked. Partial failures stay visible. Old evidence is never rebuilt automatically. The browser polls local status once a minute when this mode is enabled. Default startup disables periodic checks; explicit refresh remains available. These checks do not create a live transfer feed from a publisher's annual/lagged file.

`Refresh national benchmark` obtains [Freddie Mac PMMS](https://www.freddiemac.com/pmms). The page displays 30-year and 15-year fixed percentages with their publication and retrieval dates, attribution and methodology link. It flags a saved release older than two weeks. It is a U.S. weekly application-based benchmark, not a current Milwaukee-neighborhood average or borrower quote. It does not adjust comparison prices or enter a property's frozen packet. The original official source page and parsed fields are kept in a verified local snapshot.

## Files and boundaries

Generated app reports, editors, packets and update audits live under ignored `reports/app/`. City snapshots stay in `data/raw/property_snapshots/`, geographic snapshots in `data/raw/history_snapshots/`, and benchmark snapshots in `data/raw/mortgage_rates/`. Working notes may contain private observations; they remain local and outside Git.

The server binds only to `127.0.0.1`. It rejects foreign host/origin writes, bounded-request violations, arbitrary repository paths and generated-file traversal/symlink escapes. It serves only the owned app assets and generated app files. It is not configured as a public hosting server. The notes editor itself is self-contained and has no network submission; packet creation explicitly sends the chosen notes file to the local Python process.

If a publisher changes its schema, year label, reuse conditions or source structure, acquisition fails visibly and retains the previous checked data. No new year is added automatically. Restart the server after changing Python and reload the page after changing HTML/CSS/JavaScript. Previously generated offline editors contain their old scripts; rebuild them to get new behavior.

## Verification checkpoint

The local suite passes 273 tests across 37 modules. Node enables optional browser-controller checks; the app itself does not need it. GitHub CI ran successfully with Python 3.13/Node 24 on both Windows and Linux at the app checkpoint. That regression suite checks code with synthetic fixtures. A separate [Windows Chromium/Edge workflow](windows-browser-checks.md) has now verified actual HTML file inputs and completed browser downloads; actual native Open/Save dialogs now pass in the separate headed Windows Server workflow. Personal-desktop review remains separate.

December 28 Mac browser checks covered real address search, exact parcel selection, separate 2025/2026 reports, notes-editor generation, a six-comparison evidence packet, reopening a saved report, a separate geography-prepared rebuild, and a 390-pixel layout without page overflow. Source refresh acquired the December 28 MPROP version and reconciled all 159,950 selected-field records as unchanged from the previous snapshot; source modification and retrieval dates still changed. The official national benchmark refresh parsed the December 24 publication. No app console warnings/errors were captured during those checks. Those December 28 checks did not establish Windows browser behavior. The newer Windows automation record is linked above; native OS dialog clicks remain separate.

## What the full product still needs

This is a usable local release, not completion of every longer-term product goal. Automatic priced-transfer acquisition and verified amendment identities, current comparable neighborhood mortgage quotes, broader reviewed local histories, public hosting, additional Census/lending layers and any defensible valuation research remain separate work. [The current source/access review](release-status.md) records what is verified and what needs a different source, access, review or deployment decision. A sales-price prediction must not be relabeled as a fair-value correction.

The opt-in 24-hour mode was also started for a real check: both pinned city catalogs were checked and the national benchmark was retrieved successfully; the UI displayed the completed UTC check time. A long-running 24-hour wait was not used as a test. The final expanded page, including saved-report and periodic-mode sections, had no horizontal overflow at 390 pixels and no captured console warnings/errors.

The December 28 paste follow-up verified the alternative in a separate synthetic workspace: keep/edit versus replace choices, repeated valid imports, rejection of malformed/wrong-subject/wrong-year/excluded-parcel documents, Unicode/plain-text markup, a saved browser download, and a successful pasted-notes packet. The packet kept the exact 520-byte downloaded JSON and matching manifest identity. A subsequent invalid paste preserved the existing packet links and created no extra packet. Native OS file-dialog clicks remain unverified separately.


## Historical local-rate table

With the 2024 HMDA raw CSV present, choose `Build 2024 local-rate summary`. This reads local data only and keeps a separate immutable aggregate audit. Filter reported 2020 tract IDs; at most twenty matching rows display. The default product is conforming conventional 30-year fixed, one-unit purchase originations with the stated amortization exclusions. Counts below twenty reported rates have no mean/median in the table or its audit. This is county-wide historical data, separate from city property coverage and current national quotes. It does not assign a tract to the selected parcel or update a packet. Read [the method and reference result](historical-local-rates.md).


## Daily transfer watch

Choose **Refresh transfer source** to acquire the latest-per-parcel conveyance selection and its change audit. The first acquisition is a baseline; later parcel/date/type changes are source observations, potentially corrections. Filter locally by address or parcel digits; at most twenty accepted observations display, ordered by month then parcel. No-match filters clear previous rows. Raw method codes stay unclassified, and prices are not supplied. Future/missing/unsupported dates remain counted but excluded from the table. A saved acquisition older than two days gets a cache-age notice; that is not a measured publication lag.

The daily source label does not guarantee immediate or complete sales publication. The official dictionary documents month precision, so full API dates are not shown as confirmed transaction days. This watch never changes priced comparison cohorts or frozen packets. The optional worker now checks this source too. Read [the transfer method and verification](live-transfers.md); each computer needs its own ignored acquisition.


## Manually imported state prices

**Recent reported sale prices** reads selected public DOR XML reports imported with `src/import_retr.py`. Filter by document, address or parcel digits, then choose **Read imported prices**. The view shows both source dates, whole-return amounts, all parcels and raw method/review codes. Price states and declared scope are explicit; import time is not represented as download/publication time. Missing/corrupt data and empty matches clear the old table. The owner-free full selected audit is linked when stored within app outputs. The app never accepts the state agreement for you, imports a browser-supplied filesystem path or downloads state records in the periodic worker.

Use the panel's PowerShell example or [the import guide](retr-prices.md). Default imports live under ignored `reports/app/state_sales/`. Configure `--retr-dir PATH` to read another selected-import folder; paths outside app outputs receive no arbitrary-file link. Each import is its own selection, not a merged live-event ledger. Existing reports/packets and annual priced comparisons stay unchanged.


## Automatic local price updates

Start with `--state-price-inbox PATH` to validate completed public XML reports automatically, independent of `--check-updates-hours`. The default local scan interval is fifteen seconds (`--state-price-check-seconds 5` is available for a five-second check). Only original report names in that folder are considered; two stable scans and bounded file-identity checks precede parsing. The browser polls local intake status and reads the price table after a new checked history, without reloading the page or running an import command. This does not download from DOR.

The view prefers accumulated observations after intake is used. Earlier manual selections remain intact. Overlaps are recognized, omitted records are retained and conflicting price/date observations are all shown as unresolved. A newest file does not win. Per-file errors remain visible while valid files proceed; damaged history stays invalid rather than falling back silently. [The complete automatic-intake guide](automatic-prices.md) records Windows startup, bounds, audit files and observed browser verification.

## Public monthly XML

[The monthly-price guide](monthly-prices.md) covers the separate streaming importer for large statewide historical exports and the optional browser-assisted downloader. The operator decides whether to accept DOR's agreement; the helper handles one completed recording month and checks the actual XML before importing. Keep local intake enabled so its checked city selection accumulates into history, and wait for it to appear before importing another month. The small-report watcher retains its original filename/size limits. The verified November acquisition brought the real app to 900 observed groups from three exports. The optional helper has since completed its own full live Mac/Chrome run, with a checked archive and identical source hash; replay retained the same accumulated observations.


## January 1 native Windows follow-up

The separate headed [native Windows check](native-windows-dialogs.md) now passes actual Open/Save selection and cancellation in both Chromium and Edge on Windows Server. Each channel completed twelve scenarios and fifteen dialog actions, including chosen Unicode filenames, invalid-import preservation, completed JSON/ZIP bytes and extracted links. This supersedes the native-dialog gap in earlier dated browser entries above. Personal Windows 11 settings, printing and practical review remain separate.
