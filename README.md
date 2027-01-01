# The Red Line

A project to help Milwaukee residents examine housing valuations, understand historical redlining, and gather evidence for informed review. The first implemented foundation is an audited map of mortgage lending patterns in Milwaukee County.

## Open the local app

For the shortest setup path, use [the Windows quickstart](docs/quickstart.md). [The beta checklist](docs/beta-checklist.md) fixes the release scope and records the remaining platform checks; [the changelog](CHANGELOG.md) summarizes the candidate. [Windows browser checks](docs/windows-browser-checks.md) cover real file inputs and saved JSON/ZIP downloads. Separate [native Windows checks](docs/native-windows-dialogs.md) now pass Open/Save selection and cancellation in headed Chromium and Edge.

The main screen is now an interactive Milwaukee parcel map. Select an address-labeled outline, search an address or exact parcel ID, or use the nearby-property list; property facts, history, physical comparisons, notes and evidence summaries open in the adjacent panel. Optional checked 1937 historical areas and 2024 lending outcomes provide distinct map layers. Saved reports, source updates, imported state prices and mortgage context remain available under Sources & data. On Windows, from this repository folder after creating your environment:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe src\serve.py
```

Open [http://127.0.0.1:8767/](http://127.0.0.1:8767/). Use **Sources & data** to download missing property/sales snapshots. Choose an exact parcel on the map or through search, then select **Build evidence report**. The main map uses locally included Leaflet assets and public parcel geometry without street tiles; recent checked views can load from a bounded local cache, while unvisited/expired views still need internet access. Nearby pans and zoom-ins reuse a checked surrounding area, and unchanged parcel paths stay in place. Source requests run in the background with dated saved outlines and retry cooldowns; see [map reliability](docs/parcel-map-reliability.md). Keep the terminal open; Ctrl+C stops it. Optional publisher checks use `--check-updates-hours 24` while the server is running. Each computer keeps its own ignored data.

The selected home keeps a red outline, white halo and address label while you browse. A compact outline key distinguishes nearby parcels, previews and comparisons. Use [the property finder guide](docs/property-finder.md) for address examples, nearby filtering, selected-row navigation and Locate versus Select.

Read [the complete app guide](docs/local-app.md) for setup, map context, notes, update rules and verification. [Release status](docs/release-status.md) distinguishes this usable local release from remaining live-data, review, hosting and research work. Current neighborhood mortgage quotes and a verified real-time transfer feed are not connected.

## Watch property transfers

The app now reads the latest conveyance date/type from Milwaukee’s daily property source. Choose **Refresh transfer source**, then filter saved observations by address or parcel digits. Months, source/retrieval dates, excluded anomalies and change audits stay visible. Optional periodic checks include this source. Transfers have no supplied price or verified market-sale status and stay separate from annual priced comparisons. Read [the transfer-watch guide](docs/live-transfers.md) for Windows commands, date precision and observed coverage.

## Bring in newer reported sale prices

Wisconsin DOR’s public search offers XML exports with reported prices, conveyance/recording dates and complete parcel lists. The app now has a separate **Recent reported sale prices** view for manually imported exports. It preserves whole-return amounts, unknown/non-market conditions and source-date disagreements. Automatic local intake can detect completed reports, accumulate overlapping observations and refresh the page without import commands. State downloading remains a separate step; no imported observations automatically enter comparison cohorts. Read [the Windows import guide](docs/retr-prices.md) and [source findings](docs/sale-price-sources.md).

Start with automatic local intake on Windows:

```powershell
.\.venv\Scripts\python.exe src\serve.py --state-price-inbox "$env:USERPROFILE\Downloads" --check-updates-hours 24
```

Keep the server running and save public XML reports with their original filenames. The [automatic-intake guide](docs/automatic-prices.md) explains stable-file checks, unresolved versions, status, limits and the remaining remote-access requirement.

Public monthly XML downloading is now verified, with a separate streaming importer and an optional browser-assisted helper. The operator accepts DOR's agreement; the helper then requests and checks one selected month. This is not an unattended service. Read [the monthly Windows workflow and verification](docs/monthly-prices.md) and [source findings](docs/dor-downloads.md). The helper completed a full live Mac/Chrome run; Windows/Edge browser interaction remains a separate platform check.

## Starting question

How do mortgage application denial rates vary across Milwaukee County?

The map uses 2024 Home Mortgage Disclosure Act (HMDA) data. Local tools also download city property records and explicitly selected 2024, 2025, or 2026 sales, search addresses, and generate reports with sourced history and transparent physical comparison homes. Historical cards preserve mixed/unmapped coverage and include one reviewed D5 excerpt. Comparison cards expose recorded features, differences, sale dates/prices, and selection rules. The local app adds explicit/optional periodic publisher checks and a dated Freddie Mac national benchmark. Immediate transfer ingestion, current neighborhood quotes and valuation modeling remain separate work. Read the [product vision](docs/product-vision.md) for the purpose and implementation order.

## Plan and next session

Start with the [complete project breakdown](docs/project-breakdown.md) for one connected explanation of the purpose, architecture, data and ways to make changes. Use the [code-learning guide](docs/learning-guide.md) when you need an individual function or Python concept, and the [file-by-file walkthrough](docs/file-guide.md) for the detailed change history. The [current checkpoint](docs/next-session.md) gives the next steps, the [project plan](PLAN.md) lays out the milestones, [the methods plan](docs/methods.md) defines the lending analysis, and [the data audit](docs/data-audit.md) records the initial checks and cohort counts.

## First map

The scripts now:

1. Inspect the original CSV and summarize recorded outcomes.
2. Select a defined 2024 Milwaukee County home-purchase cohort and audit every filter.
3. Aggregate decisions by tract while preserving county and unlocated totals.
4. Download and verify Census 2020 tract polygons, then join them to the summaries.
5. Generate an interactive HTML map with a legend, tract details, coverage counts, and a searchable table.

The first map is implemented. All 295 observed tract IDs match the 302 Census boundaries. Any analysis should distinguish observed lending patterns from claims about their causes. Parcel history cards are now available in the separate property reports; a county-map historical overlay and Census context remain later layers.

## Local setup

Python 3.13 is the starting development version.

Run commands from this folder, the one containing this README. On Windows, create an environment with:

```powershell
py -m venv .venv
```

Use `.venv\Scripts\python.exe` as VS Code's interpreter. On macOS or Linux:

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

For later sessions, activate the existing environment with:

```sh
source .venv/bin/activate
```

Use `.venv/bin/python` as the interpreter in VS Code. Run `deactivate` to leave the environment.

CSV processing uses the standard library. Map generation, verified downloads, and historical geometry add the tested versions in `requirements.txt`, including Shapely and pyproj. On Windows, install them with `.\.venv\Scripts\python.exe -m pip install -r requirements.txt`; on macOS/Linux, use `.venv/bin/python -m pip install -r requirements.txt`.

## Run the pipeline

First download the raw CSV as described in [the data notes](data/README.md), and save it as `data/raw/hmda_2024_milwaukee.csv` on each computer. In Windows PowerShell:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe src\explore.py
.\.venv\Scripts\python.exe src\prepare_hmda.py
.\.venv\Scripts\python.exe src\summarize_tracts.py
.\.venv\Scripts\python.exe src\download_boundaries.py
.\.venv\Scripts\python.exe src\join_boundaries.py
.\.venv\Scripts\python.exe src\build_map.py
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
Start-Process .\reports\lending_map_2024.html
```

On macOS or Linux:

```sh
.venv/bin/python src/explore.py
.venv/bin/python src/prepare_hmda.py
.venv/bin/python src/summarize_tracts.py
.venv/bin/python src/download_boundaries.py
.venv/bin/python src/join_boundaries.py
.venv/bin/python src/build_map.py
.venv/bin/python -m unittest discover -s tests -v
```

Preparation must finish before summarization, and the join must finish before map generation. On macOS/Linux, open `reports/lending_map_2024.html` in a browser after building it. Internet access is needed for the first boundary download and for map libraries. Cached boundaries are verified and reused; `--refresh` on the downloader obtains a new copy.

Use `--csv PATH` on exploration or preparation to select a different local filename. To change the display threshold, run summarization with `--min-decisions 30`, then rerun the join and map builder so their checksums and display fields remain consistent.

Generated files stay in the ignored `data/processed` folder:

| Output | Contents |
| --- | --- |
| `hmda_2024_milwaukee_cohort.csv` | Selected records, preserving original columns. |
| `hmda_2024_milwaukee_audit.json` | Source/version details, exclusions, checksums, and counts. |
| `tract_summary_2024.csv` | Observed tract IDs, outcome counts, rates, and display eligibility. |
| `tract_summary_2024.json` | County/located/unlocated counts, thresholds, and coverage notes. |
| `mapped_tracts_2024.geojson` | Every Census tract polygon joined to its outcome counts and display status. |
| `boundary_join_2024.json` | Matched/unmatched/unlocated accounting and geographic input provenance. |

The browser report and its metadata are saved in the ignored `reports` folder. The HTML contains aggregate tract data, not application-level records. It is generated locally and is not hosted automatically.

The reference download produces 7,783 eligible decisions and 712 denials, with one record lacking a usable tract ID. All 295 observed tract IDs match Census boundaries. The map shows rates for 174 tracts, labels 121 low-count tracts separately, and includes 7 polygons with no eligible decisions reported. It uses `display_denial_rate`, which is blank below the current 20-decision threshold.

## Property facts and address lookup

This is a separate local workflow, covering the City of Milwaukee. It does not cover every municipality in the county map. The [property-source audit](docs/property-data.md) records schema findings, reuse terms, missing values, and matching coverage.

After installing requirements, run in Windows PowerShell:

```powershell
.\.venv\Scripts\python.exe src\download_properties.py mprop
.\.venv\Scripts\python.exe src\download_properties.py sales_2024
.\.venv\Scripts\python.exe src\property_lookup.py --address "W VILLA AV"
```

Search returns up to 20 candidates and the full match count. Common written direction/street words and ordered prefixes work alongside substring matching. Full ten-digit or grouped parcel IDs use exact matching; search does not geocode or infer typos. Select a taxkey from the results. For example, this reference parcel generates a report with two recorded 2024 sales:

```powershell
.\.venv\Scripts\python.exe src\property_lookup.py --taxkey "0730430000"
Start-Process .\reports\property_0730430000.html
```

On macOS/Linux, use `.venv/bin/python` and forward slashes with the same script names and arguments, then open the generated HTML. Reports include recorded assessments with their own year, physical fields, matching selected-year sales, attribution, and source/retrieval dates. The accompanying JSON preserves selected facts and audits; the browser's Print command can print or save the report.

Downloads save immutable selected-field snapshots under ignored `data/raw/property_snapshots/`. A normal rerun verifies and reuses the latest completed snapshot. Add `--refresh` to a download command to acquire another snapshot while keeping earlier ones. CLI refreshes are explicit; the running app can also make optional periodic publisher checks. These follow published data rather than providing a verified live-sale service. Owner names and mailing addresses are omitted.

The reference acquisition verifies 159,950 property records and 5,690 sales rows. It preserves repeated sales and five unmatched sale rows. The facts report provides no estimated fair price or causal conclusion. Property lookup and lending geography are not yet joined.

## Neighborhood history cards

After downloading the property/sales snapshots above, prepare historical geography for a selected parcel and rebuild its report. This checked example falls within archived area D5:

```powershell
.\.venv\Scripts\python.exe src\download_history.py --taxkey "3610133100"
.\.venv\Scripts\python.exe src\property_lookup.py --taxkey "3610133100"
Start-Process .\reports\property_3610133100.html
```

Replace the taxkey to prepare another parcel. `download_history.py` obtains the 114 Milwaukee 1937 historical polygons once, then the selected parcel shape. `--refresh` saves new versions while retaining earlier ones. Geometry is cached under ignored `data/raw/history_snapshots/`; report generation itself stays local. Without prepared geography, a report labels the match unavailable and shows only its sourced broader context.

Cards display approximate parcel overlap, historical grades or nonresidential categories, and uncovered land. Mixed/overlapping archival areas remain separate; a boundary-review flag highlights nearby lines. D5's reviewed archival description is shown only for matching parcels. City-wide open-housing history is labeled as city-wide. These historical records do not establish the cause or size of a modern valuation disparity.

Read [the source/method notes](docs/history-data.md) for dates, coverage, and attribution. Mapping Inequality's digitized spatial data use CC BY-NC 2.5; preserve that noncommercial license and credit when reusing exports. Curated text and citations live in `content/history_context.json`.

## Comparison homes

Rebuilding a property report now adds city-wide physical matches automatically using the existing verified snapshots. On Windows:

```powershell
.\.venv\Scripts\python.exe src\property_lookup.py --taxkey "0730430000"
Start-Process .\reports\property_0730430000.html
```

The first cohort supports one-unit residential parcels with usable physical inputs. It selects 2024 nonvacant residential sales, excludes the subject, keeps the latest eligible sale per parcel, and ranks using declared physical differences. The reference subject has 777 eligible sale rows across 759 other parcels; six are displayed. Expand the rules and sale details to inspect the choices. The JSON contains the full ranked pool, alternative eligible sales, row outcomes, and exact rules/input identities.

Defaults are building area within 25%, construction year within 20 years, bedrooms within one, equal full baths, half baths within one, and lot area within 50%. No distance/neighborhood restriction or sale-price magnitude determines the physical order. These historical research examples are not a current valuation or a calibrated appraisal standard. MPROP physical facts may postdate the sales; condition, location, renovations, and construction style require review. See [the comparison method](docs/comparison-method.md).

Settings are in `content/comparison_rules.json`. Copy the file before experimenting, and use `--comparison-rules PATH` plus a separate `--output-dir reports/comparison-experiment` to preserve the default report. Unsupported property types, insufficient subject fields, and no eligible matches receive distinct messages without silently widening the cohort. The complete suite has 200 tests.

## Newer sales periods

Select one year explicitly; the default remains 2024. On Windows:

```powershell
.\.venv\Scripts\python.exe src\download_properties.py sales_2025
.\.venv\Scripts\python.exe src\download_properties.py sales_2026
.\.venv\Scripts\python.exe src\property_lookup.py --taxkey "0730430000" --sales-year 2026
Start-Process .\reports\property_0730430000_sales_2026.html
```

The December 23 reference snapshots contain 5,577 rows for 2025 and 3,870 for 2026. At that frozen cutoff, the 2026 file had nonfuture dates through October 25 and a future-dated December entry retained in its audit but excluded from events/comparison eligibility. Later acquisitions use their own frozen cutoffs; they do not rewrite earlier reports. Reports show partial coverage, observed dates, and source modification/retrieval times separately. Explicit or optional publisher checks refresh these annual files; they remain separate from the DOR monthly observations. See [newer-sales notes](docs/newer-sales.md).

2025 and 2026 reports use separate `_sales_YEAR` filenames and matching annual rules. No years are pooled and missing selected data never falls back. JSON format version 2 uses `sales` and `sales_period`, replacing the old fixed `sales_2024` event-array key. Each computer downloads its own ignored snapshots and generates its reports locally.

## Location and condition review

Prepare geometry for the subject and its displayed physical matches, then rebuild the report. Use the same year and any custom comparison rules in both commands. On Windows:

```powershell
.\.venv\Scripts\python.exe src\prepare_comparison_locations.py --taxkey "0730430000" --sales-year 2026
.\.venv\Scripts\python.exe src\property_lookup.py --taxkey "0730430000" --sales-year 2026
Start-Process .\reports\property_0730430000_sales_2026.html
```

Each card now shows approximate straight-line parcel-center distance, a condition status, and checks between sale-file and current physical records. Distances describe location without changing the physical rank. Current and sale-era condition remain unverified; the selected sources cannot establish maintenance, renovation quality, or interior condition. The report supplies a printable checklist for dated evidence and flags differing or unresolved recorded facts.

Geometry uses the existing local cache. Missing, absent, ambiguous, and corrupt geometry remain distinct; report generation itself makes no network requests. `--refresh` on preparation obtains new parcel versions while keeping old ones. The added `comparison_review` JSON retains geometry source dates/checksums, calculated centers/distances, raw record checks, selected year, and comparison-input identities. Open desired location details before printing. See [review source/method notes](docs/location-condition.md).

## Export an evidence packet

Build a property report first. Export that exact report as a concise summary and portable ZIP:

```powershell
.\.venv\Scripts\python.exe src\build_evidence_packet.py --report .\reports\property_0730430000_sales_2026.json
```

The command prints the summary and ZIP paths under `reports/evidence_packets/evidence_TAXKEY_sales_YEAR_TIMESTAMP/`. Open `packet.html`, or extract `packet.zip` and open the extracted summary. Browser Print / Save as PDF prints the summary; keep its supporting files alongside it. The exporter does not generate a PDF automatically.

The summary includes facts, the recorded assessment year, selected sales and coverage limits, comparisons, distances, disagreements, scoped history, evidence questions, and source dates. The ZIP retains the full original report/audit byte for byte, plus a file manifest and reading instructions. It displays offline and never refreshes sources or submits anything.

Default selection includes every displayed comparison. Repeat `--comparison-taxkey TAXKEY` to request a displayed subset; original ranks and omitted displayed keys remain visible, while the full pool stays in the audit. `--notes PATH` adds explicitly supplied dated/reference notes as unverified observations. Start from `content/evidence_notes.example.json`, edit the subject/year, and keep working notes under ignored `data/raw/evidence_notes/`. Read [packet instructions and notes schema](docs/evidence-packet.md) before adding observations.

## Edit notes in the browser

Generate an offline editor from the same checked report you will use for the packet:

```powershell
.\.venv\Scripts\python.exe src\build_notes_editor.py --report .\reports\property_0730430000_sales_2026.json
```

Open the printed `notes_editor.html` path. Add dated observations/questions, import a notes file or paste complete JSON, and download validated notes. Optional browser drafts keep unfinished fields only in that browser/address. A download request still needs the browser's save step to finish and keeps the edit warning active; check the saved file. No notes are submitted to a server. Rebuild the editor after pulling changes to pick up updated browser code.

Use the downloaded file with `build_evidence_packet.py --notes PATH`, or select/paste notes in the local app packet form. Repeat matching `--comparison-taxkey` options on both commands for a subset. Subject/year and permitted parcel choices are fixed to the checked report. The editor includes exact adjacent copies of the original report/audit for reference and preserves unverified labels. See [notes-editor instructions](docs/notes-editor.md) for Windows setup and draft limits, and [transfer checks](docs/notes-transfer-checks.md) for confirmed saved-download and native Open/Save results.

Read [the historical local-rate method](docs/historical-local-rates.md) for the fixed 2024 product, sample counts, low-count suppression and raw-data setup. The app can build/filter that summary without changing property reports.

## Project layout

```text
the_red_line/
├── data/
│   ├── README.md       # data sources and download notes
│   ├── raw/            # original downloads, kept locally
│   └── processed/      # generated datasets, kept locally
├── notebooks/          # exploratory notebooks
├── content/            # reviewed historical text and comparison settings
├── src/                # shared rules and executable Python scripts
├── tests/              # rules and pipeline checks using synthetic records
├── templates/          # local app, reports, notes editor, map panel and styles
├── docs/               # file walkthrough, methods, audit, and checkpoint
├── .editorconfig       # basic formatting defaults
├── .gitignore
├── README.md
├── PLAN.md
└── requirements.txt
```

## Data and configuration

Read [the data notes](data/README.md) before adding a dataset. Raw and processed datasets stay out of Git; their source and preparation notes belong in the repository.

The current pipeline uses local data files and needs no API keys or `.env` file. Environment files are already ignored if credentials become necessary later.

## Working on the project

Keep changes small and commit completed steps with short, casual, lowercase messages. Push after every two or three commits, or when wrapping up a session.

Project status: the local property-evidence workflow and lending-map baseline are implemented, with source revision audits, optional publisher checks and national weekly and separately labeled historical local-rate context. The local suite has 273 tests across 37 modules; separate Windows browser checks cover fourteen scenarios per channel. The [native dialog guide](docs/native-windows-dialogs.md) records twelve completed scenarios per headed Windows channel, including actual Open/Save dialogs. See [release status](docs/release-status.md) for the remaining source-access, review, hosting and research work; the broader product vision is not declared complete.
