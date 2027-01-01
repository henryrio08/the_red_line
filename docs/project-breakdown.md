# The Red Line: the whole project, explained

This is the main explanation to read before the individual file notes. It describes how the pieces fit together, what the code is trying to protect, and where to make a change. You do not need to memorize every function or read the chronological development log first.

For a first pass, read sections 1–4. Then run the app and follow the example in section 5. Return to the rest when you want to change something. The [learning guide](learning-guide.md) is the function reference; the [file guide](file-guide.md) explains individual implementation changes. The [release status](release-status.md) records the latest test and live-download results, which can change faster than this overview.

## 1. What we are building

The Red Line helps someone start with a Milwaukee home, examine recorded facts and comparisons, understand documented historical context, and assemble evidence for further review. The purpose is to help residents question housing valuations and inherited assumptions about neighborhoods.

The main workspace is an interactive parcel map. Selecting an address-labeled outline, searching an address or parcel ID, or choosing from the nearby list opens a property/evidence panel alongside it. The selected home keeps a red outline, white halo and address label, with a return control when you move away. Nearby rows link their focus/hover highlights to loaded outlines and can jump to a selected home hidden by a filter or another page. Locate previews a loaded parcel in dashed amber while keeping your current report and notes open; Select uses the protected exact-property flow. [The finder guide](property-finder.md) explains search examples and loaded-area limits. Historical areas and lending outcomes are optional, separately labeled layers. On phones, the map comes first and the tools follow below. The app brings together information that usually lives in separate places. A homeowner can look at a property's recorded size and assessment, inspect physically similar homes across the city, see where an archival map covers the parcel, add dated observations and questions, and export a packet with its sources attached.

The code currently organizes evidence. It does not calculate the one correct price for a home, establish why an individual appraisal differs, or decide that someone discriminated. Those conclusions need more than a pattern in public data. Training a model on existing prices would also reproduce aspects of those prices unless its target and evaluation were carefully designed.

There are two connected purposes in the repository:

| Part | Question it answers |
| --- | --- |
| Property-evidence app | What do the records say about this home, which comparisons were selected, and what needs further investigation? |
| Lending-map pipeline | How do reported 2024 mortgage-denial outcomes vary across Milwaukee County for a defined application group? |

The property app covers the **City of Milwaukee**. The lending map covers **Milwaukee County**. A county tract is not automatically a named neighborhood, and a city property file does not cover every municipality in the county.

## 2. The architecture in plain language

There is no database or account system in the current project. Python reads and checks local files, builds results, and serves a browser interface on your computer. The browser sends requests to that Python program. Versioned files keep the stored record.

```mermaid
flowchart TD
    S[Public sources and local HMDA input] --> D[Download or import and validate]
    D --> C[Checked versioned local data]
    B[Browser: HTML, CSS, JavaScript] --> A[serve.py: local HTTP routes]
    A --> L[LocalApp: coordinate the work]
    L --> C
    C --> R[Build property facts, history and comparisons]
    R --> F[Frozen HTML report and JSON audit]
    F --> N[Notes editor and saved notes]
    F --> P[Evidence packet builder]
    N --> P
    P --> Z[Printable summary and portable ZIP]
```

Each language has a specific job:

| Language or format | Job here | Example |
| --- | --- | --- |
| Python | Check data, calculate results, manage files, serve the app | `src/local_app.py` |
| HTML | Give the page its content and structure | `templates/app.html` |
| CSS | Control typography, color, spacing and layout | `templates/app.css` |
| JavaScript | Respond to clicks, request results and update the browser | `templates/app.js` |
| JSON | Store structured settings, results and audits | `content/comparison_rules_2026.json` |
| CSV | Store tables from sources and analysis stages | Property snapshots and HMDA input |
| XML | Store nested DOR returns, including all their parcels | Public RETR exports |

The visible app and a generated report are different things. The app is a running workspace. A generated report is a saved result that can be reopened later. Changing the app's CSS does not redesign an earlier saved property report: that report uses its own template and saved bytes.

### Why there are several Python layers

`serve.py` understands HTTP requests: which URL was requested, whether the input is allowed, and which result to return. `LocalApp` in `local_app.py` understands the application's workflow: search for parcels, create a report, refresh a source, build an editor or export a packet. The individual modules understand the subject matter: comparison eligibility, archival overlap, source dates or note validation.

This lets the browser and command-line tools reuse the same rules. A comparison does not become eligible merely because the browser asked for it differently.

The server binds to `127.0.0.1`, the local computer. It restricts the host/origin and the files it serves. Starting this server does not publish a public website. Opening `templates/app.html` directly also does not replace starting the server: its requests need the running Python app.

## 3. Where things live

| Folder | What belongs there | When you edit it |
| --- | --- | --- |
| `src/` | Python behavior and data rules | A calculation, validation rule, command or workflow changes |
| `templates/` | Browser pages, styles and JavaScript | Presentation or browser interaction changes |
| `content/` | Reviewed history, comparison settings and a notes example | A sourced description or supported setting changes |
| `tests/` | Invented inputs and checks of important behavior | A data rule or failure case needs protection |
| `docs/` | Methods, setup, learning material and verification | Explain how the project actually works |
| `data/raw/` | Local source input and downloaded snapshots | Usually generated or supplied locally |
| `data/processed/` | Derived lending/rate data | Generated by analysis commands |
| `reports/` | Generated property reports, app outputs and packets | Generated by builders and app actions |

`.gitignore` excludes downloaded data, generated outputs, virtual environments and local secrets. GitHub stores the code, settings, invented tests and explanations. A second computer gets those files when you pull, but it still needs its own data and Python environment. Your notes and downloaded files are not automatically backed up by a code push.

### The source files, grouped by purpose

Read these by the feature you want to understand, rather than alphabetically.

| Feature | Files and responsibilities |
| --- | --- |
| Local app | `serve.py` handles routes and local access; `local_app.py` coordinates actions; `update_worker.py` performs optional publisher checks. |
| City property and annual sales | `property_sources.py` defines allowed sources/fields; `download_properties.py` saves checked snapshots; `sales_periods.py` handles year-specific dates/codes; `property_lookup.py` searches and builds reports; `property_finder.py` shares conservative address/ID matching and bounded owner-free labels. |
| Physical comparisons | `comparison_homes.py` selects and ranks candidates; `comparison_view.py` presents their differences; `report_sections.py` keeps optional details available in screen and print views. |
| Historical geography | `history_sources.py` and `download_history.py` obtain checked shapes; `neighborhood_history.py` intersects parcels with archival areas and builds cards. |
| Location and condition review | `prepare_comparison_locations.py` obtains relevant parcel geometry; `comparison_review.py` checks distance/record differences; `review_view.py` presents the review questions. |
| Evidence and notes | `evidence_packet.py` validates report/notes data; `build_evidence_packet.py` packages it; `packet_view.py` renders its summary; `build_notes_editor.py` creates the editor. |
| Transfer and state-price observations | `conveyances.py` handles the city's latest transfer fields. `import_retr.py` handles small public XML; `import_retr_monthly.py` streams monthly XML; `download_retr_monthly.py` assists public browser downloading. `watch_retr.py` watches completed local reports; `retr_history.py` accumulates observations. |
| Source changes and rates | `snapshot_changes.py` compares selected snapshot rows; `mortgage_rates.py` reads the national benchmark; `local_mortgage_rates.py` summarizes the fixed historical HMDA product. |
| Main map | `property_map.py` validates bounded public parcel views and checked local context; `parcel_cache.py` reuses checked windows and coordinates one background browsing worker; `property_map.js` renders parcels, facts, history and comparison locations; `property_picker.js` labels outlines and manages nearby filtering, paging and loaded-only previews. `local_app.py` and `serve.py` connect exact selection and frozen report summaries. |
| Lending map | `hmda.py` holds shared cohort rules; `explore.py` inspects input; `prepare_hmda.py` selects records; `summarize_tracts.py` counts outcomes; `download_boundaries.py` obtains tract shapes; `join_boundaries.py` joins them; `build_map.py` creates the map. |

## 4. What each data feature means

The most consequential project mistakes would be giving one measure another measure's name. Keep these distinctions when editing the interface or calculations.

### Property facts and annual comparisons

MPROP is the city's property-record source. It supplies parcel identifiers, recorded physical characteristics and assessment fields. An assessment has its own year. It is not automatically today's sale price or a lender's appraisal.

Annual sales files are selected explicitly for 2024, 2025 or 2026. They have their own source coverage and date checks. The report uses one year at a time. Downloading a file today does not make all of its sales recent.

The first comparison cohort supports one-unit residential subjects with the required recorded characteristics. Eligibility checks remove unsuitable rows, including the subject's own sales. Remaining parcels are ranked by declared physical differences such as building area and construction year, with deterministic tie-breaking. The rules are inspectable in `content/comparison_rules*.json`.

These comparisons are city-wide. Neighborhood labels, historical grade and distance are not ranking inputs. Approximate parcel-center distance is displayed separately. The report also distinguishes MPROP building area from the sales file's finished-area field; similar-sounding fields are not silently substituted.

The displayed list is short, but its JSON keeps the full eligible pool and row accounting. A candidate's recorded sale price is evidence to review, not a price adjustment formula. Maintenance, interior condition and renovations are not established merely by matching public-record fields. Read [the comparison method](comparison-method.md) and [location/condition notes](location-condition.md) when changing this area.

### Neighborhood history

The app intersects the parcel's full polygon with digitized Milwaukee 1937 HOLC polygons. It preserves partial coverage, multiple areas, source overlaps and uncovered land. An unprepared parcel and a parcel outside the archive's coverage are different states.

Historical grades describe a discriminatory historical system. They are not the app's present-day judgment of a neighborhood. Curated text lives in `content/history_context.json`; D5 has an individually reviewed local excerpt. Broader city history stays labeled as broader history instead of being assigned to every parcel as a local event. Adding more history requires source review, not filling an empty card with plausible prose. See [history methods](history-data.md).

### Transfers and reported state prices

The city transfer watch stores the latest conveyance date/type per parcel. It has no supplied sale price and is not a complete event history. The interface uses month precision for this source.

DOR returns can supply a reported whole-return amount, separate conveyance and recording dates, source codes, and a nested parcel list. One return can cover several parcels. A $500,000 return with two parcels remains one $500,000 whole-return amount; the code does not invent two separate parcel prices.

Missing price, reported zero, positive price and invalid value remain distinct. Gift, partial-interest, related-party, exempt or otherwise unusual transfers are not automatically ordinary market sales. No warning flags also does not certify an arm's-length sale.

Small public-search XML and large statewide monthly XML use different intake paths. The monthly importer reads the whole file in bounded pieces, checks its recording-month scope and retains entire returns containing a city parcel. The browser helper waits for the operator's agreement decision before selecting/downloading XML. Current commands and live-test results belong in [the monthly guide](monthly-prices.md), not in an assumed permanent endpoint or publication schedule.

Accumulated history recognizes identical source bytes and overlapping selected content. Different observed values under the same county/document reference stay unresolved. A newer filename does not choose a winner; an absent record in a partial export does not delete the earlier observation. Imported DOR prices remain separate from the annual comparison cohort.

### Lending and mortgage rates

The lending pipeline defines an eligible 2024 application group before calculating denial rates. Its decision denominator includes originated, approved-but-not-accepted and denied records; withdrawn and incomplete applications are outside it. Tracts with too few decisions have their display rate suppressed rather than shown as zero. The county totals also account for records without usable tract locations.

There are two separate mortgage-rate views. Freddie Mac PMMS is a dated **national weekly benchmark**. The local HMDA view is a **historical 2024 product group**, restricted to reported conforming conventional, one-unit, thirty-year fixed-rate originations. It shows counts and suppresses small tract estimates. Neither is a current quote for a Milwaukee neighborhood or an individual borrower. See [the lending method](methods.md) and [historical-rate definition](historical-local-rates.md).

## 5. Trace one action through the code

Start the app from Windows PowerShell in the repository folder:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe src\serve.py
```

Open [the local workspace](http://127.0.0.1:8767/). Keep the terminal running. If the environment does not exist yet, first run `py -m venv .venv`. If data is missing, use the app's source controls or the [setup guide](local-app.md). Python installed on the computer and the `.venv` environment are related but distinct: the explicit `.venv\Scripts\python.exe` command chooses this project's interpreter and packages.

Now search an address and follow this path in VS Code:

1. The form is in `templates/app.html`. `app.css` controls its appearance.
2. `templates/app.js` catches the submit event and requests `/api/search?q=...`. The text is encoded for a URL.
3. `serve.py` accepts that local route and calls `LocalApp.search`.
4. `local_app.py` loads a checked MPROP snapshot and calls `search_properties` in `property_lookup.py`. Shared `property_finder.py` accepts common direction/street words, omitted direction/suffix words and ordered prefixes, while retaining substring matching. A complete ten-digit or grouped parcel ID uses exact matching.
5. Matching parcel choices return as JSON. JavaScript labels the expandable results with the submitted search; the user chooses the exact parcel instead of the program guessing an ambiguous address.
6. Selecting a search result or map outline calls `openMapProperty`, the `/api/map/property` route and `LocalApp.map_property`. Checked MPROP facts, exact parcel geometry and sourced history appear in the panel. **Build evidence report** then calls `LocalApp.create_report` and shared `build_report`. It uses the selected annual sales data, comparison rules and prepared context.
7. The builder creates HTML and a JSON audit. The app verifies the pair and publishes the completed version.
8. The report opens in the adjacent evidence panel. `PropertyMap.openReport` reads frozen facts/comparisons from `/api/map/report`; browsing geometry remains separate. Shortcuts reach notes and packets, which open inside named frames in that panel. An open editor or selected/pasted notes activates the keep/switch choice before a different property/report replaces the workspace.

That is the repeating pattern: **input → validate → read checked data → calculate → save complete result → display**. If a number is wrong, trace backward along that path before changing how it is formatted.

### Reports, notes and packets

The report's HTML is the readable document. Its JSON carries structured facts, source identities, methods and the full comparison accounting. A checksum links the expected HTML bytes to that audit. The report's section index leads from property facts through comparisons, questions, history and sources. Comparison cards put recorded physical differences before the deeper source checks. The print layout includes repeat sales, record checks and selection rules even when their screen sections are collapsed: `report_sections.py` reuses the same escaped content in a print presentation.

The notes editor starts from one frozen report and its allowed parcels. Notes contain user observations, references and questions. They remain unverified statements and do not overwrite recorded source facts. Browser drafts help with unfinished work; a portable notes JSON file is a separate saved copy. Its section index follows the writing workflow, and each observation groups parcel/date/time context before the longer reference and statement. Character counts follow the same trimmed Unicode rules as validation, flagging excess text while leaving it intact. The keeping-work area separates browser drafts from portable downloads, and the replacement choice returns keyboard focus to a visible writing field.

The app also accepts a notes file or pasted notes JSON for a packet. If either input is present when you open a different report, the app keeps your current report visible and asks whether to stay or switch and clear those inputs. Copy any pasted text you want to retain before confirming. Reopening the same report preserves the inputs. This choice protects the working page; it does not delete saved notes files or undo a report already built.

The evidence builder validates the report and optional notes, records included/omitted comparisons, and packages the original supporting files with a manifest. A manifest lists the files and their identities. Its summary has a matching section index, six labeled physical facts with signed differences for each comparison, dated source details and a print layout. The original report/audit are copied exactly, so an older supporting report keeps its earlier design. A source refresh or template edit does not rewrite an earlier packet. See [notes](notes-editor.md) and [packet structure](evidence-packet.md).

## 6. Why the code has so many checks

Most of the project's length comes from preserving meaning through real-world input and failures, rather than from a complicated prediction algorithm.

| Check | Problem it prevents |
| --- | --- |
| Keep taxkeys as strings | Losing leading zeroes and matching the wrong parcel |
| Check columns and field types | Quietly treating a changed source schema as the old one |
| Keep zero separate from missing | Inventing a price/rate or making unavailable data look measured |
| Save source and retrieval dates separately | Calling an old event a new sale because it was downloaded today |
| Count excluded rows | Hiding which records were removed from a denominator or comparison pool |
| Verify hashes | Reading bytes that differ from their saved audit |
| Stage, then publish | Replacing working data with a half-written file |
| Retain previous versions | Making older reports impossible to explain after a refresh |
| Limit files, rows and requests | Letting malformed or unexpectedly large input consume unlimited work |
| Separate notes from recorded facts | Making a user's interpretation look like a publisher's record |

A hash identifies bytes; it does not prove the publisher's claim is true. Validation proves that input follows the checked contract; it does not independently certify every transaction. Tests prove particular behaviors under their tested conditions; they do not establish causal fairness or a browser workflow that was never actually run.

## 7. What updates automatically

The app has two optional background workers. They run while `serve.py` is running, not as an installed operating-system service.

`--check-updates-hours 24` enables periodic publisher checks for property records, the city conveyance selection, the pinned 2026 annual sales resource and the national benchmark. City metadata is checked before downloading changed rows, with additional handling when a formerly future date reaches the cutoff. Errors stay visible; an unchanged catalog timestamp is not a new event.

`--state-price-inbox "$env:USERPROFILE\Downloads"` enables local public-XML intake. It waits for stable completed small-report files, checks them and accumulates observations. A monthly command publishes a checked selected snapshot which this worker can also seed into history. Wait for a new selection to appear before importing another month. This folder worker does not itself download from DOR or accept agreements.

The browser periodically reads local status so new checked data can appear without a page reload. Those local status requests are different from polling a government website. A saved property report still stays frozen even when the app's current source panels update.

## 8. How to make changes yourself

Choose one visible behavior first. Find its owning layer, make one change, and check the result before expanding it.

| Change you want | Start here | What to verify |
| --- | --- | --- |
| Typography, spacing or colors | [App CSS](../templates/app.css) | Readability, keyboard focus and a narrow screen |
| Headings or page structure | [App HTML](../templates/app.html) | Preserve IDs used by JavaScript and useful form labels |
| A browser action/loading state | [App JavaScript](../templates/app.js) | Success, failure and repeated/overlapping actions |
| A Python workflow behind a button | [LocalApp](../src/local_app.py), then the shared builder | Valid inputs, invalid inputs and preserved previous files |
| Comparison selection | [Rules](../content/comparison_rules_2026.json) and [selection code](../src/comparison_homes.py) | Eligibility/rank accounting and source identity |
| A historical excerpt | [Curated history](../content/history_context.json) | Source support, geographic scope and clear attribution |
| A source field | Source definition, importer, audit and presentation together | Actual field meaning, missing values and source changes |

### A small learning exercise

Copy `content/comparison_rules_2026.json` to `data/raw/my_comparison_rules.json`. In that copy, change `display_limit` from 6 to 4. After the 2026 property/sales data is available, choose a real eligible subject taxkey and run:

```powershell
.\.venv\Scripts\python.exe src\property_lookup.py --taxkey "YOUR_TEN_DIGIT_TAXKEY" --sales-year 2026 --comparison-rules data\raw\my_comparison_rules.json --output-dir reports\learning-experiment
```

Replace the placeholder with the selected parcel. Predict the result before running: fewer candidates should display, while the full eligible pool should stay the same. The output should record the new rule-file hash. This teaches configuration, function arguments, file paths and reproducible output without changing the project's default method. Changing an eligibility tolerance is a different experiment: that can change the pool itself.

For behavior changes, run the related tests, then the full isolated suite when the affected feature works:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

Tests use invented records and temporary folders, so they should not need private downloads or overwrite real evidence. GitHub runs the suite on Windows/Linux and checks browser-script syntax. A purely visual edit is better checked by looking at the actual page than by adding a test that repeats a CSS declaration.

Use Git to inspect and save a coherent change: `git status`, `git diff`, then a short lowercase commit message. Keep original data/notes backed up separately; ignored files do not enter ordinary commits.

## 9. The programming concepts worth learning first

| Concept | What it means in this project |
| --- | --- |
| Function | A named operation with inputs and a result, such as `search_properties(csv_path, query)` |
| Module/import | One Python file can reuse a function from another instead of copying its rules |
| Dictionary | Named values, such as a record's `taxkey`, date and price state |
| List | Several records or candidates in an ordered collection |
| String versus number | A taxkey is an identifier; a price is an amount. They need different treatment |
| `None` | No usable value, not necessarily a numerical zero |
| Exception | A failure is raised and handled rather than quietly converted to an empty successful result |
| Class | Related state and operations, such as `LocalApp` holding the configured data locations |
| HTTP/API | The browser asks the local Python program for structured results through named routes |
| `async`/`await` | Let a browser/network operation finish before continuing without pretending its result already exists |
| Background worker/lock | Repeat work separately; coordinate shared builds so they do not interfere |
| Immutable snapshot | Keep a completed data version instead of modifying it in place |

Learn these while tracing one feature. You do not need to learn machine learning, every Python library or every source function before changing a heading, fixing a field or understanding a report.

## 10. What remains unfinished

The local evidence workflow is usable, but the entire anti-redlining product is not declared finished. Current limits include richer individually sourced histories, independently attributable condition evidence and feedback from people reviewing actual packets. Windows Chromium/Edge automation now verifies HTML file inputs and completed downloads, and a separate headed run verifies actual native Open/Save selection and cancellation. A person’s Windows 11 review remains separate. Paste import is a distinct tested path.

Monthly public downloads and daily latest-per-parcel observations do not create a verified instantaneous, complete sales ledger. Current neighborhood mortgage quotes, public hosting, broader geographic coverage and any defensible valuation model remain separate work. A deployed service would need its own privacy, operational and access design; changing a local port binding is not a complete deployment plan.

For the exact current state, read [release status](release-status.md). For a task-specific command or source question, use [the local app guide](local-app.md), [monthly prices](monthly-prices.md) or [the learning reference](learning-guide.md). Keep this document as the map of the project; use the detailed explanations when you reach the part you want to change.


### Where the project stands

The project is a working local research prototype, with property reports, physical comparisons, scoped history cards, notes, evidence ZIPs and a separate 2024 lending map. It has real public-data imports and optional local update checks. It is not yet the complete publicly hosted product: unattended timely sale acquisition, current neighborhood mortgage quotes, broader archival review, practical user testing and deployment remain. Valuation modeling would be a separate research effort, with evaluation and domain review before individual value claims.

The lending map now has the same field-guide presentation, a direct map/table navigation path and readable display states. Its new `lending_map.js` helpers manage layout and filtering, while the existing audited Python pipeline continues to own every count, rate and suppression decision. The latest detailed milestones and external dependencies remain in [release status](release-status.md).


The main map now returns dated saved outlines or progress immediately instead of waiting on a city transfer in the HTTP handler. Saved views survive local server restart, while one browsing worker checks updates. This cache is separate from immutable evidence. The [reliability guide](parcel-map-reliability.md) explains its limited window retention and failure recovery; notes stay open through browsing retries.


Nearby map movement now reuses one checked surrounding rectangle, normally with a small bounded cushion beyond the screen. It can avoid HTTP within that recent area. The renderer indexes parcels by object ID and retains unchanged Leaflet layers instead of clearing every path on every poll. Counts and dates describe the checked area; this browsing optimization does not change property facts, comparisons or frozen evidence. See [pan/zoom behavior](parcel-map-reliability.md#smoother-pans-and-zooms).


Property discovery now has its own small browser component. Global search accepts familiar written address forms or an exact parcel ID. A nearby list groups loaded geometry, pages and filters labels and offers Locate separately from Select. Labels use a checked city-record snapshot; outlines use the city's geometry service. Their dates remain independent. The amber preview reads only loaded paths and cannot change a report or notes; choosing Select reaches the same protected exact-key flow as a map click. The [finder guide](property-finder.md) walks through the controls, and the learning reference inventories the new helpers and methods.


## Finish and use the local beta

The current feature set is frozen for the first local beta candidate. [The Windows quickstart](quickstart.md) is the shortest path to running it; [the fixed beta checklist](beta-checklist.md) records acceptance checks and remaining native Windows/browser and practical-review gates. The changelog summarizes the candidate without replacing the code explanations.

The release checks now cross the actual process boundary: one test starts the documented server command; another sends HTTP requests to a real loopback AppServer and downloads a packet built from invented checked snapshots. It reconciles every ZIP/manifest member, exact original report files and notes bytes, and checks failure preservation. This caught a Windows-specific double-binding problem that local Mac/Linux checks missed. `AppServer.server_bind` now establishes exclusive Windows port ownership before delegating to the standard server. Code CI verifies that behavior; it still cannot prove a native browser dialog or practical usefulness of a packet.

A beta source tag contains code, templates, rules, tests and documentation. Each computer installs its own dependencies and obtains/copies its own ignored data and outputs. The tag does not include reports, notes, snapshots or a Python environment and does not deploy a public service. The larger live-data, research and hosting goals remain separate from this local candidate.


## Follow the Windows browser checks

The optional browser workflow runs the actual app and notes editor in Windows Chromium and Edge, using temporary invented sources. It clicks the HTML file input, handles the browser chooser event, imports real JSON files and verifies keep/replace/repeat/rejection. It saves actual browser downloads, compares exact notes/original-report/manifest bytes, opens an extracted packet from disk and follows its relative report link. These checks passed in both channels; [the Windows browser guide](windows-browser-checks.md) records the observed versions and limits.

That work exposed a decoder bug: File.text can replace an invalid UTF-8 byte with a valid replacement character before JSON parsing. A structurally valid document could therefore enter the form with altered text. The editor now reads bytes and uses a fatal UTF-8 decoder before JSON validation. A valid encoding mark, CRLF, emoji and a legitimately encoded replacement character remain supported. Imported notes remain supplied observations. Rebuild an editor to obtain its new embedded script.

The browser run is headless on Windows Server, with chooser selection and saving handled by automation. It proves those browser/file boundaries, separately from a person clicking a desktop Open/Save dialog. The separate headed native run below covers actual Windows dialogs; personal-desktop and practical review remain in the beta checklist.

## Follow the native Windows boundary

The separate native driver opens a visible Chromium or Edge browser in its own temporary profile. The app still reads three invented checked parcels through its real server and builders. When a file control opens Windows Open or Save As, the driver verifies that the window belongs to its browser, records the controls and screenshot, and clicks the actual Windows button. Modern Edge can put this dialog in a separate broker process, so matching only the browser's process ID would miss it. An ownership chain ties that process back to the launched browser.

The file path is entered into the native filename field and read back before confirmation. Windows represents an emoji using two UTF-16 units, which exposed a buffer-size error in the optional automation library. The helper replaces the selected text through the native edit operation with correct Unicode marshalling. A matching field is still only one check: the exact chosen filename must exist afterward, with stable nonempty bytes that pass JSON or packet validation. A saved ZIP must keep the supplied notes and original reports exactly and reconcile every manifest hash.

Cancellation is checked separately. Native Open cancellation must preserve the form. Native Save As cancellation must preserve the edited text and warning and create no additional completed file. Edge can keep an unfinished download file; the result records that temporary state separately instead of calling it a saved notes copy. The test finishes by closing only its owned browser and temporary fixture. Normal users need none of the optional Windows automation dependencies.

The [native dialog guide](native-windows-dialogs.md) records the repeat commands and observed-result scope. A hosted Windows Server test and a person's Windows 11 desktop review are different evidence; neither establishes that a report's conclusions are useful without practical review.
