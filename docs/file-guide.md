# File-by-file walkthrough

This is a chronological file walkthrough. Older counts and capability statements describe their checkpoints; the December 28 local-app sections at the end are the current implementation. Start with [the local app guide](local-app.md) and [release status](release-status.md), then use [the complete code inventory](learning-guide.md) while reading source.


This is the reading guide for the code completed so far. It explains the purpose, main steps, and reason for each file. The assistant now implements files and saves explanations here; the user can review the changes at their own pace.

The newer-sales work extends `property_sources.py` with pinned 2025/2026 resources and their own raw field contract. Those years use `SoldasVacantFlag` rather than 2024's `SoldAsVacantLand`; no download column is silently renamed. `read_resource` also verifies the catalog's year label. The source tests now include each newer schema and rejection of a mismatched reporting-year label. See [the newer-sales notes](newer-sales.md).

## Comparison settings: [content/comparison_rules.json](../content/comparison_rules.json)

This file records the first comparison method's scope, version, physical tolerances, ranking order, repeated-sale rule, and six-home display limit. The cohort covers one-unit residential parcels with selected 2024 sales across the City of Milwaukee. These are declared project settings, not calibrated appraisal adjustments. Separating them from code lets the user inspect and experiment with numeric windows while preserving a record of exactly which settings generated a report. The [comparison method notes](comparison-method.md) explain the definitions and timing limits.

## Comparison selection: [src/comparison_homes.py](../src/comparison_homes.py)

`load_rules` validates the supported cohort and editable windows. `numeric_value` uses `Decimal` to reject missing, nonfinite, negative, or invalid integer data without converting unknowns to zero. `physical_features` reads the same MPROP fields for the subject and candidates, returning unresolved fields explicitly. `json_numbers` turns internal decimal values into serializable numeric fields while original source strings remain in the audit.

`csv_rows` checks headers and row shape while streaming. `build_comparisons` reads the small sales file, then retains only current property records whose keys appear in those sales or identify the subject. It avoids loading every city property's fields into memory. It requires one subject record and distinguishes unsupported property types, insufficient subject fields, and a valid search with no matches.

`physical_differences` calculates candidate-minus-subject differences; relative area differences use the subject as denominator. `evaluate_sale` applies exclusions in a fixed order and attributes each sale row to its first failed condition. Checks include subject self-sales, property type/units, vacant-land flags, date/price validity, unmatched or ambiguous current parcels, physical-field quality, assessment year, known construction after sale, and each declared physical window.

Eligible rows are grouped by parcel. The latest eligible sale is retained for display; the highest API row ID breaks a same-day tie. All eligible alternatives remain in JSON. Physical ranking is lexicographic: relative building-area difference first, followed by year, bedrooms, full baths, half baths, relative lot area, and parcel ID. It uses no sale-price magnitude or assessed value. The complete ranked pool is retained even when only six homes are displayed. Row outcomes reconcile to all source sales; input and rule checksums are checked again before returning the result.

## Comparison checks: [tests/test_comparison_homes.py](../tests/test_comparison_homes.py)

Twelve tests use invented homes and sales. They protect inclusive window boundaries, signed differences, subject exclusion, unsupported/incomplete states, source/physical exclusions, repeated-sale selection, same-date ties, price/assessment/input-order independence, separate building/finished area measures, a display limit that preserves the full pool, exact row accounting, and rejection of duplicate source IDs or unsupported settings.

## Comparison presentation: [src/comparison_view.py](../src/comparison_view.py)

This file turns the checked comparison result into HTML without selecting homes or estimating a price. `difference_label` displays signed differences and preserves exact matches as `same`. `render_candidate` shows one ranked home's recorded address, selected-year price/date, parcel identity, physical inputs, and candidate-minus-subject differences. Expandable details retain eligible repeated sales and distinguish sale-file finished area from the current MPROP building-area measure.

`render_comparisons` adds the subject's matching inputs, an explicit state message, the bounded set of candidate cards, and an expandable rule/accounting table. Unsupported property types, missing subject fields, and no eligible matches remain different messages. Rules and rank precedence stay visible; the full pool remains in the JSON export. A number-formatting function is passed in by the report builder so existing missing-value/currency formatting can be reused without a circular import. Text and HTML attributes are escaped before rendering.

## Comparison presentation checks: [tests/test_comparison_view.py](../tests/test_comparison_view.py)

Three tests reuse the small invented comparison fixtures to verify displayed date/area differences, source timing, escaped addresses, row accounting, distinct unavailable/no-match views, zero half-bath counts, and visibility of repeated sales. The fixture module is imported without exposing its TestCase class to this module's test loader, so the selection tests are not counted twice.

## Historical geography: [src/history_sources.py](../src/history_sources.py)

This module obtains the exact selected parcel shape and the Milwaukee 1937 Mapping Inequality polygons. `request_json` uses verified HTTPS and rejects error objects or non-JSON pages. `polygon_geometry` checks polygon type, validity, positive area, finite coordinates, and a Milwaukee longitude/latitude envelope. It preserves shapes without silent repairs. `collection_features` checks complete GeoJSON and its coordinate declaration.

`index_archive` verifies the city ID, unique area IDs and labels, A–D grades, and the two nonresidential categories. `validate_parcels` requires the exact taxkey and unique object IDs. It preserves zero or multiple matches as explicit states instead of choosing a location. `download_parcel` compares the service's matching object-ID list against its returned geometry so a truncated reply cannot look like a complete match.

`snapshot_directory`, `save_snapshot`, and `load_snapshot` manage immutable, timestamped geometry versions under ignored `data/raw/history_snapshots/`, verifying checksums, source URLs, source vintage, and attribution. A latest pointer advances only after saving a complete version. `download_archive` pins the current 114-feature source and records CC BY-NC 2.5; `download_parcel` records the city's geometry timestamps separately from retrieval. A normal cached run makes no network request. The [history-source notes](history-data.md) explain the map date, license, and matching limits.

## Download command: [src/download_history.py](../src/download_history.py)

This small CLI downloads the historical polygons and, when `--taxkey` is supplied, that parcel's geometry. Its `main` connects options to the source functions and prints verified feature counts. `--refresh` keeps earlier versions. Keeping network acquisition separate lets report generation remain a local, reproducible operation.

## Geographic source checks: [tests/test_history_sources.py](../tests/test_history_sources.py)

Five tests use invented polygons and injected requests. They reject wrong-city/duplicate archive IDs, unknown grades, invalid polygons, projected coordinates passed as longitude/latitude, wrong coordinate declarations, mismatched parcels, incomplete responses, and altered cached files. They also preserve no-match versus ambiguous-match states, cache reuse without a connection, earlier snapshot versions, and the previous pointer after a failed refresh.

The requirements now add Shapely 2.1.2 for established polygon operations and pyproj 3.7.2 for coordinate transformations. Both are pinned to versions installed in the development Python 3.13 environment. Install the updated requirements on Windows before running the new modules.

## Historical prose: [content/history_context.json](../content/history_context.json)

This tracked JSON contains reviewed text and citations rather than application records. It records the map vintage and grade labels, a grading-system explanation, a city-wide open-housing card, and one individually reviewed D5 description. Each card declares its scope. D5's paraphrase identifies prejudice in the archival remarks without adopting that language as the app's description of present-day people. Additional area cards can be curated here after reviewing their sources; missing local excerpts are never invented.

## Historical cards: [src/neighborhood_history.py](../src/neighborhood_history.py)

`load_context` checks the text's map version and required citations. `intersect_areas` validates the prepared inputs and transforms longitude/latitude to NAD83 / UTM zone 16N (`EPSG:26916`) with fixed longitude/latitude axis order. Shapely intersects the full parcel with every historical area. The denominator is the modern parcel's projected area. All matching areas remain visible, including commercial/industrial categories without a residential grade.

Coverage uses the union of intersections, so overlapping archival areas cannot double-count covered land. The result retains individual shares, union coverage, uncovered land, and overlapping-source area. It distinguishes a complete match, partial coverage, multiple areas, overlapping archive polygons, no digitized coverage, no parcel, and ambiguous parcels. A 25-metre boundary flag asks for review; it is an app heuristic, not a measured historical-map accuracy estimate.

`build_history` reads only local snapshots and creates deterministic cards from checked facts. Missing preparation is a separate state from a genuinely outside-coverage parcel. It includes a reviewed local excerpt only when the area ID, label, and grade agree. `share_label` avoids rounding a tiny overlap into a displayed zero or a partial share into an apparent exact 100%. `render_cards` escapes prose, list items, and citation attributes. The returned audit records source snapshot metadata, method, projection, software versions, and the curated-content checksum.

## Historical matching checks: [tests/test_neighborhood_history.py](../tests/test_neighborhood_history.py)

Eight tests use small invented rectangles to check complete/outside coverage, a half-mapped parcel, a two-grade parcel, overlapping historical polygons, nonresidential areas, missing/ambiguous parcels, and a close boundary without overlap. Narrative checks require matching D5 identity, retain citations and city-wide scope, escape HTML, reject missing citations, and distinguish unprepared geography from actual map coverage.

## Property foundation: [src/property_sources.py](../src/property_sources.py)

This module records the exact public resources and selected fields for city property facts and separate 2024, 2025, and 2026 valid-sales files. The source IDs are pinned so the app cannot silently switch reporting years. The field lists intentionally omit owner names and mailing addresses. Current API field names, source limitations, and the dictionary findings are recorded in [the property-source audit](property-data.md).

`fetch_action` reads the public CKAN catalog or datastore using verified HTTPS and rejects failed API envelopes. `read_resource` checks the pinned catalog entry, complete-copy flag, and stated reuse terms, returning attribution and source dates. `normalize_taxkey` preserves ten-digit parcel identifiers as strings and accepts their grouped display format. `site_address` assembles address components while preserving a low/high number range and suffix.

Keeping this contract separate makes downloads and later lookup agree on identifiers and fields. It does not interpret sale prices or assign property values. In particular, the legacy tract field is not used to attach parcels to the newer lending geography.

## Property foundation checks: [tests/test_property_sources.py](../tests/test_property_sources.py)

Five tests use invented catalog records and addresses. They protect leading zeroes, reject malformed IDs, preserve address ranges, check that selected fields omit owner information, and stop acquisition if catalog terms or completeness change. No real records or network calls are needed.

## Property snapshots: [src/download_properties.py](../src/download_properties.py)

This CLI downloads `mprop`, `sales_2024`, `sales_2025`, or `sales_2026` through the public datastore, selecting only the agreed fields. `validate_page` checks field names and types, exact totals, page shape, and strictly increasing API row IDs. Every page must contain the expected number of records. Parcel IDs must retain their verified source format. The API row ID orders acquisition; the parcel taxkey connects property and sales records. Several sales may legitimately share one taxkey.

`download` streams pages into a temporary CSV, counts missing entries and repeated parcel keys, and records assessment-year coverage. It checks the total again and rereads catalog metadata at the end. A source change or incomplete response stops publication. Null and empty API text both become empty CSV cells; other text is preserved without guessing numeric meanings.

Completed snapshots live under `data/raw/property_snapshots/DATASET/TIMESTAMP/`, each with `records.csv` and `metadata.json`. Their metadata includes attribution, source dates, retrieval dates, selected columns, counts, and the CSV checksum. The script changes `latest.json` only after saving a complete snapshot. `--refresh` makes another directory and preserves earlier ones. These are local project exports of selected API fields, not byte-identical copies of the publisher's complete CSV.

`load_snapshot` resolves that pointer and verifies the source contract, checksum, headers, and row count. A normal rerun uses the verified local copy without network requests. This is manual refresh, not an automatic live feed, and paginated API reads do not guarantee a transactional snapshot even with the consistency checks. `main` connects CLI options and prints progress.

## Snapshot checks: [tests/test_property_download.py](../tests/test_property_download.py)

Four tests use an invented three-row API split across pages. They check complete acquisition, attribution, missing counts, leading zeroes, cache reuse without network, preservation of older snapshots, and rejection of modified CSVs. Failure cases include repeated/out-of-order row IDs, short pages, changed totals/schema/catalog metadata, estimated totals, and malformed parcel IDs. A failed refresh must leave the prior pointer and snapshot usable.

## Address lookup: [src/property_lookup.py](../src/property_lookup.py)

This file provides a local address search and builds one parcel's facts report. `search_properties` performs a case-insensitive substring search on site addresses, returns at most 20 candidates, and also returns the full match count. It normalizes whitespace, not street abbreviations or unit identities. The user chooses a ten-digit taxkey; shared addresses never automatically choose a parcel.

`find_property` requires exactly one property record with that key. `recorded_sales` keeps every nonfuture matching source row from the selected year and sorts by parsed date and API row ID. Repeated `PropertyID` values are not collapsed into one sale: that field must not be mistaken for a unique transaction identifier. Missing sales do not establish that the property never transferred. Matching uses current parcel IDs, so splits or renumbering need later historical crosswalk work.

`number_label` uses `Decimal` to format source numbers without binary floating-point rounding. Missing text, invalid values, and zero area/year entries receive explicit labels. Other zero counts remain recorded zeroes with a nearby explanation that source defaults can occur. The report preserves raw selected values in its JSON alongside the presentation.

`build_report` verifies property/sales snapshots, builds comparisons with `build_comparisons`, and checks that their input hashes match those snapshot audits. It asks `build_history` for geographic context, renders the checked components, and writes HTML/JSON under ignored `reports/`. JSON includes the subject, sales, historical matches, full comparison pool and row audit, source versions, generation time, and HTML checksum. `--comparison-rules` selects a settings file, and `--history-dir` selects a local geography cache. Rule files are protected from output-path collisions. The report supplies historical evidence without estimating a fair price or assigning a lending tract. There is no browser search service yet.

## Property presentation: [templates/property_report.html](../templates/property_report.html)

The template presents the address, recorded assessment and its own year, structural fields, selected-year sales, source attribution, and distinct source/retrieval dates. A JSON download keeps the exact selected facts and provenance available beside the report. Print CSS supports the browser's Print command. It is not a separately generated PDF feature.

The Neighborhood history section now adds a full-width geographic-match card followed by scoped historical cards. Desktop cards use two columns; mobile uses one, and print styles let the section span pages while keeping individual cards together. The D5 report showed four cards with working source targets and its reviewed excerpt; the outside-coverage report showed three cards and no D5 excerpt. Browser checks found no page overflow at 390 pixels and no console errors or warnings in the checked reports. Individual historical area links, city-wide sources, and license attribution remain visible.

The comparison section now shows the subject's physical inputs, up to six cards with source dates/prices and signed differences, repeat-sale details, and expandable selection rules with row accounting. Desktop uses two columns and mobile one. Browser checks verified all six real reference candidates, opening the rule table and first sale's source details, the separate sale-file finished-area label, and no page overflow at 390 pixels. The commercial reference property showed an unsupported comparison state and retained all four history cards. No console errors or warnings were reported. Open desired details before printing; JSON always retains the full comparison audit.

CSS uses four highlight cards on a wide screen, two on a narrow screen, and stacks detailed facts and source panels on mobile. A real two-sale property was checked at desktop width and 390 pixels: both source sales appeared, the assessment year remained separate from the sales year, the JSON link targeted the generated file, and the page had no horizontal overflow. The browser reported no warning/error console entries. Source text is escaped before substitution; only builder-generated table and definition markup is inserted as HTML.

## Lookup checks: [tests/test_property_lookup.py](../tests/test_property_lookup.py)

Nine tests cover shared-address ambiguity and bounded search results, duplicate/missing parcel records, repeated sales ordered without treating a property ID as a transaction ID, out-of-year sales, missing/invalid number formatting, escaped HTML, recorded assessment year, empty sales, historical integration, a rendered comparison with its complete JSON audit, matching source identities, and report checksums. They use invented facts and a mocked property snapshot loader, with an isolated history-cache path; loaders have separate integrity tests. The full suite now contains 123 tests.

## 1. [src/hmda.py](../src/hmda.py): shared lending rules

This file holds definitions that several scripts need. It does not read the dataset merely because another file imports it.

- Paths locate `data/raw` and `data/processed` from the repository, independently of the terminal's working folder. `Path` builds paths correctly on Windows and macOS.
- `ACTION_LABELS` translates numeric strings into outcome descriptions. `DECISION_ACTIONS` selects codes 1, 2, and 3 for our denominator.
- `COHORT_FILTERS` describes the full analysis cohort as ordered triples: a name, a CSV field, and allowed values. `is_cohort_member` requires all of them. Exempt flags such as `1111` remain excluded, with no assumption that they mean no.
- `check_columns` rejects missing or duplicate headers. `check_row` rejects uneven rows and unknown outcome codes. These checks catch input problems before calculations look plausible.
- `decision_summary` calculates outcome counts and the denial rate in one place. A rate is a number from 0 to 1; no decisions produces `None`, which JSON represents as `null`.
- `has_usable_tract` checks an identifier's length, ASCII digits, and county prefix. Passing this check does not prove that a matching boundary exists.
- `file_sha256` identifies an exact file for reproducibility. `write_json` saves readable metadata. `check_output_paths` prevents exports from overwriting source files.

Keeping these rules together prevents the exploration, preparation, and aggregation scripts from quietly using different definitions. A `frozenset` is an unchangeable collection used for membership checks such as `action in DECISION_ACTIONS`.

## 2. [src/explore.py](../src/explore.py): inspect the original download

This is the first program we worked through together. It reads the CSV and prints its columns, total records, outcome counts, and two decision summaries. It leaves the source file unchanged.

`argparse` supports an optional `--csv` argument. Without it, the script uses the standard `hmda_2024_milwaukee.csv` filename. `csv.DictReader` produces a dictionary for each row; `Counter` accumulates totals without loading the entire CSV into memory. The counters for all outcomes and principal-residence home purchases remain separate.

The purchase counter requires action 1, 2, or 3; home-purchase purpose 1; and principal-residence occupancy 1. This is an intermediate group, before the full property and product filters. The shared `decision_summary` function supplies the calculation, while `print_decision_summary` handles the terminal formatting. `:.2%` prints a ratio as a percentage with two decimal places; `:,` adds thousands separators.

The `with` block closes the file automatically. `utf-8-sig` handles UTF-8 files with or without a byte-order marker. A `try`/`except` block turns file and validation failures into readable errors and a failing exit status. `main()` organizes the work, and the `if __name__ == "__main__"` guard runs it only when the file is executed directly.

For our reference download, the program finds 31,163 records and 99 columns. All-purpose decisions total 24,514, including 5,943 denials (24.24%). The intermediate purchase group has 8,428 decisions and 872 denials (10.35%). Those summaries describe different application groups; they are not historical-redlining findings.

## 3. [tests/test_hmda.py](../tests/test_hmda.py): check the rules with small examples

These tests use Python's built-in `unittest` module. Each test checks a meaningful analysis rule: all loan types are allowed, each cohort condition can exclude a record, exempt flags stay excluded, purchased and withdrawn records do not enter the denominator, empty groups have no rate, and malformed identifiers or CSV records are rejected.

The examples are invented and small enough to calculate by hand. This gives us a check independent of the real dataset's totals. `eligible_row()` supplies a valid starting record; tests change one field at a time. The path setup lets the test runner import our scripts from the repository's `src` folder.

Run the checks from the project folder with `python -m unittest discover -s tests -v`, using the project's Python executable.

## 4. [src/prepare_hmda.py](../src/prepare_hmda.py): build the analysis cohort

Exploration helped us understand the download. Preparation produces the consistent set of records that later analysis will use. `prepare(source, output_dir)` reads the original CSV, applies the full shared cohort definition, and writes two files in the ignored `data/processed` folder:

- `hmda_2024_milwaukee_cohort.csv` preserves every original column for selected records, including records whose tract identifier is missing.
- `hmda_2024_milwaukee_audit.json` records source and output checksums, the cohort version, row counts, every filter's input and output counts, excluded values, and county/unlocated summaries.

The inner loop checks filters in order. `break` stops at the first failed condition, attributing an exclusion once. Python's `for/else` runs its `else` block only when the loop finishes without `break`; that is where accepted records are written. This makes each step's removals reconcile with the preceding step. Exempt values appear explicitly in the audit rather than becoming silent missing data.

`tempfile.TemporaryDirectory` holds incomplete outputs while the program validates the entire source. The script checks that the source did not change during reading, then replaces the final files only after processing succeeds. This preserves prior exports when a bad source fails partway through. The two final replacements are separate filesystem operations; downstream checksum checks will detect an interrupted or mismatched CSV/audit pair.

The command accepts `--csv` and `--output-dir`; neither option is needed for our usual folder layout. Errors return a nonzero exit status with a readable message. The CLI prints filter counts so a person can follow the narrowing process before trusting the output.

The reference cohort has 7,783 decisions and 712 denials (9.15%). One denied record lacks a usable tract identifier. Keeping it in the county total prevents the later map from silently changing the county's denominator.

## 5. [tests/test_pipeline.py](../tests/test_pipeline.py): check exports and file handling

This test file builds small CSVs in temporary folders, runs preparation, and reads back its files. Its independent sample includes eligible records, nondecision outcomes, a different county, an investment property, an exempt product flag, and a missing tract.

The checks verify exact totals and exclusion counts, unchanged source bytes, matching checksums, readable JSON, empty datasets, preservation of repeated-looking records, and preservation of previous outputs when a later source is invalid. Aggregation tests also cover threshold boundaries, missing tract IDs, mismatched audits, and calculation of county rates from counts rather than an average of tract percentages. Generated test files are removed automatically when each test finishes. No real mortgage records are committed as test fixtures.

## 6. [src/summarize_tracts.py](../src/summarize_tracts.py): create tract summaries

This program reads the prepared cohort and its audit, then writes `tract_summary_2024.csv` and `tract_summary_2024.json` under `data/processed`. It is the bridge between individual application records and the tract-level map.

Before counting, `summarize` checks the cohort version and compares the CSV's checksum with the audit. It rechecks that each record belongs to the declared cohort, and compares its final counts with the preparation totals. This catches accidentally combining an old export with a new audit or passing an unfiltered CSV into aggregation.

`defaultdict(Counter)` creates an outcome counter for each tract as needed. Records without a usable tract go into a separate counter, while all records enter the county counter. The program checks each eligible outcome: the tract sum plus the unlocated count must equal the county count. The county rate uses county counts, not the mean of tract rates.

Each CSV row contains the string tract identifier, year, cohort version, three outcome counts, total decisions, observed denial rate, display rate, and display status. `denial_rate` retains the observed ratio. `display_denial_rate` is blank below the chosen minimum, and `display_status` explains why. This keeps the underlying calculation auditable while giving a later map a field that applies the display rule. A future map must use the display field.

`--min-decisions` defaults to 20 and must be positive. The cutoff is inclusive: exactly 20 qualifies. Metadata records the cutoff and counts coverage at 10, 20, and 30 so its effects are visible. For the reference file, 174 of 295 observed tract IDs qualify at 20; the other 121 remain in the CSV as low-count rows.

The JSON also contains county, located, and unlocated summaries. It explicitly marks `boundary_joined` as false. This script has no boundary file, so it cannot establish real map features or produce all county tracts with zero eligible decisions. An absent row is not evidence of zero applications. The separate join script establishes boundary coverage.

The metadata now includes `summary_csv_sha256`, identifying the exact tract-summary CSV. The mapping step checks it before joining geometry, so an old summary file cannot silently accompany new metadata or a different display threshold. Rerun summarization after pulling this addition to generate the checksum.

## Run the first map on Windows

From the project folder in PowerShell, after pulling the changes and using the correctly named local raw CSV:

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

Exploration is optional inspection. The remaining scripts run in order: preparation, aggregation, boundary acquisition, ID join, and HTML rendering. No API keys are needed for this stage. The virtual environment, raw download, geographic files, and generated reports remain local, so each computer installs requirements and regenerates its own outputs after pulling the code. The source download is cached after verification.

To use another raw filename, append `--csv "path\to\your-file.csv"` to the preparation or exploration command. To change the display minimum, append `--min-decisions 30` to the summarization command, then rerun the join and map builder. Their input checksums and threshold validations prevent mixing outputs from different runs.

## Documentation files

| File | Purpose |
| --- | --- |
| [README.md](../README.md) | Starting point: environment setup, Windows/macOS commands, outputs, and current status. |
| [PLAN.md](../PLAN.md) | Completed lending-map milestones and the expanded address-report roadmap. |
| [docs/product-vision.md](product-vision.md) | Anti-redlining purpose, proposed user journey, verified source constraints, and implementation priorities. |
| [docs/learning-guide.md](learning-guide.md) | Architecture, every current source function, Python concepts, tests, and worked modifications. |
| [docs/next-session.md](next-session.md) | Short resume checklist and the current agreement that the assistant codes and saves explanations. |
| [docs/methods.md](methods.md) | Research definitions and limits, with the implemented summary fields aligned to the code. |
| This file | The walkthrough to read alongside each implementation and test file. |

The walkthrough and resume checklist are updated as the implementation advances. They replace the earlier checkpoint that asked the user to write the first CSV reader.

## 7. [src/download_boundaries.py](../src/download_boundaries.py): get real tract shapes

The CSV identifies tracts but contains no polygon coordinates. This file obtains the matching 2020 geography from the Census Bureau's [TIGERweb Census 2020 tract layer](https://tigerweb.geo.census.gov/arcgis/rest/services/Census2020/tigerWMS_Census2020/MapServer/6). It queries Milwaukee's GEOID prefix and requests longitude/latitude geometry (`outSR=4326`) as GeoJSON. Using a direct county GeoJSON response avoids a large shapefile/geospatial-library installation for this identifier-based join.

`request_json` uses verified HTTPS with the certificate roots provided by `certifi`. That keeps the downloader independent of differences in operating-system certificate setup. The two requests obtain the county's object-ID list and its polygons. The program checks their counts agree, rejecting truncated responses. The object-ID request was chosen because the service's count-only query returned inconsistent results during development.

`index_boundaries` verifies every feature: a unique 11-character Milwaukee tract ID, matching state and county attributes, polygon geometry, closed rings, and finite longitude/latitude coordinates. It checks structure and coordinate ranges, not all geometric topology. No area or historical-exposure calculation is performed here.

The saved files are `data/raw/milwaukee_tracts_2020.geojson` and `milwaukee_tracts_2020.metadata.json`. Metadata records the exact service and query URLs, source vintage, retrieval time, coordinate system, feature count, and file checksum. Cached files are reused after validation. `--refresh` obtains a new verified copy; temporary files prevent an incomplete response from replacing a previous good download.

The verified reference download contains 302 polygons. These raw geographic files stay out of Git. Run `python src/download_boundaries.py` using the project's Python executable after installing requirements.

## 8. [tests/test_boundaries.py](../tests/test_boundaries.py): check geographic inputs

These tests use invented polygon features and inject a fake request function, so they require no live Census connection. They reject duplicate/wrong-county IDs, nonpolygon or missing geometry, and invalid coordinate ranges. They also verify caching, refusal to save an incomplete county response, and rejection of a modified file whose checksum no longer matches its metadata.

## [requirements.txt](../requirements.txt): install the map tools

The map stage adds Folium 1.0.0 and certifi 2026.11.20, pinned to the versions checked in the development environment. Folium produces interactive HTML maps; certifi supplies trusted HTTPS roots. Pip installs the supporting packages required by these dependencies. The earlier CSV scripts still need no third-party imports.

## 9. [src/join_boundaries.py](../src/join_boundaries.py): attach counts to polygons

This file connects the lending table to geography by the 11-character tract ID. `join` first verifies the summary and boundary file checksums, cohort/year/county, boundary vintage and coordinate system, and required columns. `parse_summary_row` checks integer outcome counts, their sum, the calculated rate, and the display cutoff. A modified rate or mismatched threshold cannot quietly appear on the map. Duplicate IDs are rejected rather than multiplying records during a join.

The join starts with every boundary polygon. When a matching summary exists, it attaches that tract's counts and display fields. When none exists in the complete audited table, it attaches zero eligible decisions, missing rates, and `no_eligible_decisions` status. Low-count records retain their separate status and blank display rate. Those two cases should look different on a map.

Summary IDs with no matching polygon are retained in the audit with their outcome counts. The code reconciles county totals across three groups: mapped records, records with unmatched IDs, and records without usable IDs. This prevents a failed geographic join from silently changing the denominator. The outputs are `data/processed/mapped_tracts_2024.geojson` and `boundary_join_2024.json`, including a checksum tying the audit to its exact GeoJSON.

`counter_from_summary` validates aggregate objects. The rates stored in those objects must agree with their counts. This consistency check is separate from verifying file identity with a checksum: both are needed to make accidental file mixups visible.

The reference join matches all 295 observed tract IDs to 302 Census boundaries. Its categories are 174 `enough_data`, 121 `low_count`, and 7 `no_eligible_decisions`. It maps 7,782 decisions, with one unlocated record retained in the 7,783-decision county total.

## 10. [tests/test_join.py](../tests/test_join.py): verify the geographic accounting

Synthetic records and polygon features check the full join. Tests cover the difference between low counts and zero eligible decisions, unmatched IDs retained in the audit, rejection of modified summary files, duplicate keys, inconsistent display thresholds, and an incorrect boundary vintage. Small counts make the expected mapped/unmatched/unlocated totals independently checkable.

## 11. [src/build_map.py](../src/build_map.py): generate the browser report

The map is an HTML report produced from the joined GeoJSON and its audit. It never loads application-level records in the browser. `validate_map_inputs` checks the cohort, year, geography, checksum, outcome counts, display statuses, and county reconciliation before rendering.

`style_feature` uses a fixed sequential purple scale for displayed rates. Low-count tracts are gray and no-decision tracts are pale, with distinct labels. The builder uses only `display_denial_rate` for color, hover text, and the table. It removes the analytical `denial_rate` field from the browser data so a low-count rate is not accidentally exposed by a different UI component. Counts remain available; this threshold is about statistical stability, not a privacy guarantee.

Folium supplies Leaflet map behavior: panning, zooming, tract highlighting, tooltips, and click popups. The map's initial bounds favor tracts with land area so the water-only geography does not dominate the view. All boundary features remain in the data. The county totals include unlocated and unmatched records; the sidebar makes their coverage separate from mapped decisions.

The generated page has a descriptive browser-tab title, and the map container has a named region for assistive technology. Browser checks verified a tract popup (22 decisions, 3 denials, 13.64%), table filtering by ID, and a 390-pixel-wide layout without horizontal overflow. A mobile popup for an 18-decision tract correctly showed no displayed rate. No browser console errors were reported in those checks.

The builder escapes names before placing them in HTML and inserts only checked numeric values into the page. `Template` fills placeholders in the separate presentation file. A deep copy keeps UI labels and display changes from modifying the audited input. The report and metadata are written through temporary files; metadata records the exact joined input and generated HTML checksum.

The outputs are `reports/lending_map_2024.html` and `lending_map_2024.metadata.json`. The `reports` directory is now ignored by Git, like processed data. Run the builder on each computer to regenerate it. Open the HTML file in a browser; internet access loads the map libraries and street tiles. This step creates a local report and does not publish a website.

## 12. [templates/map_panel.html](../templates/map_panel.html): explain the map on screen

This file holds the sidebar's HTML, CSS, and small table-search script. Keeping presentation separate lets you change typography, spacing, colors, or explanatory text without editing the counting logic.

The sidebar shows the cohort's year, county counts and rate, a map legend, display threshold, coverage, the denominator explanation, source attribution, and a tract table. The search box filters table rows by tract ID or name. HTML `details` elements keep longer explanations and the table available without crowding the opening view. Table headers and the search label provide a text-based alternative to interacting only with map polygons.

CSS gives desktop users a fixed sidebar beside the map. A media query stacks the sidebar and map on narrower screens. Dollar-sign placeholders are replaced by Python's `Template`; their values come from the validated audit and generated table rows, not manual duplication of statistics.

## 13. [tests/test_map.py](../tests/test_map.py): verify report rendering

The rendering tests use three invented tract features: enough observations, a low count, and no decisions. They check the county and displayed rates, distinct missing-data labels and colors, table markup, escaping of HTML in source names, metadata checksums, rejection of a modified join, and rejection of a low-count feature whose display rate was incorrectly filled. These tests do not need a network connection; live browser checks complement them.

## Annual coverage: [src/sales_periods.py](../src/sales_periods.py)

`sales_definition` requires an explicitly supported integer year. `vacant_status` reads that year's actual field and maps only declared codes to `N`/`Y`; unknown values remain unknown. `profile_sales` checks CSV structure, dates and parcel IDs, counts all twelve months and missing-value strings, and retains raw flag counts. It distinguishes the latest source date from the latest nonfuture date and retains future-dated row identities for exclusion downstream. This prevents a future typo from making a sparse current-year file look fully current.

The downloader stores this profile before publishing a completed snapshot. `load_snapshot` recomputes it against verified CSV bytes and the frozen retrieval date, comparing stored profiles when available. For older snapshots, it returns a derived profile without editing the original files. Five tests in [test_sales_periods.py](../tests/test_sales_periods.py) cover adapters, observed coverage, future anomalies, wrong/invalid dates, and preservation of the previous snapshot after a rejected refresh.

## Annual comparison settings and presentation

[comparison_rules_2025.json](../content/comparison_rules_2025.json) and [comparison_rules_2026.json](../content/comparison_rules_2026.json) preserve the original physical windows and ranking with explicit annual method IDs. No sales periods are pooled. `default_rules` in the comparison selector chooses these only for a supported selected year. Custom rules must declare that same year. The selector reads the year's actual schema, applies `vacant_status`, and rejects future sale dates using the frozen snapshot cutoff supplied by the report. Its JSON records the year and cutoff alongside exact input hashes.

`comparison_view.py` labels prices, cohort rules, and repeated-sale selection using the resolved year. Timing language refers to the MPROP snapshot without assuming it always follows every sale. Three additional comparison tests exercise both newer schemas and their rendered labels, rule/schema mismatches, unknown vacancy flags, out-of-year dates, and future events. The original 2024 selection checks remain in place.

## Selecting a report period

`property_lookup.py` accepts `--sales-year 2024`, `2025`, or `2026`, defaulting to the original 2024 baseline. It loads that exact snapshot and chooses its annual comparison settings; missing selected data never falls back. `recorded_sales` retains selected-year matching rows only through the snapshot retrieval date. The report profiles the verified file, supplies that same frozen cutoff to comparison selection, and preserves the profile including future anomalies.

The template now labels the selected year throughout and adds a coverage section showing the published row count, raw observed date endpoints, latest nonfuture date, and excluded future-row count. Source modification and retrieval dates remain separately labeled. Newer reports use `property_TAXKEY_sales_YEAR.html/.json`; 2024 retains `property_TAXKEY.html/.json`. This allows multiple periods to coexist without overwriting the baseline.

JSON format version 2 replaces the old fixed `sales_2024` array with `sales`, adds `sales_period`, and names the actual annual source inside `sources`. The `sales` array excludes future entries; their identities remain in the coverage audit and original source CSV. Consumers must check `format_version` and `sales_period.reporting_year`. Two additional report tests protect selected-source isolation, filenames, raw flags, anomaly exclusion, coverage text, source/checksum identity, and preservation of existing reports when the chosen year is absent. The annual-sales checkpoint passed 81 tests; the current suite passes 123 across nineteen modules.

## Final newer-sales verification

At the annual-sales checkpoint, all 81 tests passed. Real report generation preserves the original 777 eligible 2024 sale rows / 759 other parcels and produces 773 / 755 for 2025 and 585 / 575 for 2026, with six displayed in each period. The 2026 commercial report retains its unsupported comparison state and history. Browser checks verified separate 2024/2025/2026 labels and counts, visible 2026 coverage/anomaly notes, expanded rules/accounting, and the year-specific JSON target. The 2026 report had no horizontal page overflow at 390 pixels and no captured console warnings/errors. The viewport was restored afterward.

The downloader's terminal summary also distinguishes the raw maximum date from the latest nonfuture date and prints the future-row count. This keeps the command-line freshness summary consistent with the report. The current learning guide inventories all 98 top-level Python source functions. README, plan, source/method notes, data notes, and Windows checkpoint now describe the same annual workflow and JSON version.

## Location and condition source review: [docs/location-condition.md](location-condition.md)

The source audit establishes which observations this next layer can honestly show. MPROP has no verified maintenance/interior-condition measure, and its legacy violation/raze fields are documented as unmaintained. We therefore keep condition unresolved and review evidence gaps explicitly. Exact parcel geometry can support approximate centroid distances, while sale/current fields can expose recorded disagreements. Neither changes comparison rank or price. These contracts are written before implementation so later calculations and labels have a stated meaning.

## Review calculations: [src/comparison_review.py](../src/comparison_review.py)

`parcel_location` loads an already verified exact-taxkey polygon snapshot and projects it into EPSG:26916. It uses the entire feature's centroid, including multipart geometry. Missing preparation, zero matches, and multiple features are separate states. Corruption and invalid shapes raise errors. Source versions, geometry timestamps, retrieval dates, and checksums remain attached to every computed point.

`record_checks` compares sale-file construction year, units, bedrooms, and full/half baths with their current MPROP counterparts using finite integer parsing. It retains raw values and distinguishes agreement, disagreement, and unresolved inputs. Zero half baths remains a usable recorded count; unknown text never becomes zero. Building and finished area are deliberately excluded because their definitions differ.

`build_review` processes only displayed candidates and returns a separate review object with straight-line centroid distances, record checks, source identities, questions for dated condition/location evidence, and software versions. It never modifies the comparison pool, eligibility, prices, ranks, or display flags. Condition is explicitly not established, even when all checked records agree.

## Geometry preparation: [src/prepare_comparison_locations.py](../src/prepare_comparison_locations.py)

`main` loads the explicitly selected year and rule file, rebuilds physical comparisons, checks their hashes against verified property/sales snapshots, and invokes `prepare_locations`. That helper obtains only the subject and displayed candidates, reusing the existing `download_parcel` cache and integrity checks. No archival download is required. Each parcel is saved atomically and independently; if a later query fails, earlier verified parcels remain available. `--refresh` keeps older versions. Rebuild the report after preparation; ordinary report generation stays offline.

Eight checks in [test_comparison_review.py](../tests/test_comparison_review.py) cover an independently checked geodesic distance, full multipart centroids, actual zero distance, missing/absent/ambiguous geometry, corrupt caches, raw record disagreements and unknowns, displayed-only preparation, source provenance, and unchanged comparison selection.

## Review presentation: [src/review_view.py](../src/review_view.py)

`geometry_dates` formats verified source Unix-millisecond timestamps in UTC, leaving absent/invalid dates unresolved rather than substituting retrieval time. `render_location_source` shows distinct geometry states and source/retrieval dates with snapshot IDs. `render_candidate_review` adds approximate distance, unestablished condition, and a table of selected-sale versus MPROP record checks. A measured zero distance stays visible; a tiny positive distance is labeled `less than 0.01 mi` rather than rounded to a misleading zero. Raw style and record values are escaped before display.

`render_review_overview` shows the subject's unresolved condition, available-distance count, physical source dates, and questions for dated evidence. The checklist is printable guidance; it does not claim observations were made or saved. Four tests in [test_review_view.py](../tests/test_review_view.py) protect these labels, source-date handling, rounding, and HTML escaping.

`comparison_view.py` accepts an optional review object and attaches its items by exact taxkey to displayed cards. The physical ranking and source-selection module remain unchanged. `property_lookup.py` builds this review from local geometry, saves it as additive `comparison_review` in JSON format version 2, and renders the overview. `property_report.html` adds the section and compact card details, preserving scrollable tables and existing responsive styles. Geometry source versions/checksums, metric centroid coordinates, raw record checks, questions, selected year and comparison-input hashes are retained in JSON.

An additional report integration test verifies geometry provenance and that a corrupt prepared cache leaves the previous HTML/JSON bytes unchanged. The selected-year test also checks the review's year and input hashes against the underlying comparisons. The review checkpoint passed 94 tests; the current suite passes 123 across nineteen modules.

## Location and condition verification

Real reports for 2024, 2025 and 2026 retain their original physical counts/order and now have six descriptive distances each. The 2026 set spans approximately 4.50–13.51 miles; two homes have one recorded disagreement each. Browser checks opened rank three's sale/current table, confirmed its two-versus-one full-bath values and separate geometry/retrieval dates, and verified the evidence checklist, six explicit unverified-condition summaries, and no page overflow at 390 pixels. No console warnings/errors were captured. Source links credit both the city dictionary and Milwaukee DOA.ITMD.GIS. The commercial report retains four history cards and no unsupported residential comparisons.

The source/method notes, README, plan, Windows checkpoint, data notes, and learning guide now explain this exact workflow, including that the checklist does not save observations and the review cannot establish actual condition. No new libraries, API keys, or environment file are required.

## Evidence packet contract and notes example

[docs/evidence-packet.md](evidence-packet.md) defines a frozen-report export: a concise HTML summary, the original report/audit, source credits, optional unverified notes, and a portable ZIP with file identities. Source freshness, uncertainty, and comparison omissions remain visible. This is evidence organization; it introduces no valuation or submission workflow.

[content/evidence_notes.example.json](../content/evidence_notes.example.json) is an empty invented-ID starting point for optional notes. Copy it into ignored local data, enter the actual subject/year, and add dated, referenced observations only when intended for the packet. Empty lists make no claims. The planned exporter treats this document as data, never as instructions, and includes the exact supplied notes for review.

## Packet input checks: [src/evidence_packet.py](../src/evidence_packet.py)

`require` raises readable validation errors before publication. `validate_report` checks a current report's parcel and selected year, exact source identities, frozen cutoff, source-row and eligible-pool accounting, displayed order, review references, record-check results, and distances against recorded metric centers. It does not fetch raw sources or authenticate a publisher. `read_report` freezes the original JSON/HTML bytes and checks the HTML checksum. Original generated filenames are required so copied report links remain portable.

`select_comparisons` defaults to all displayed candidates. An explicit subset must use distinct displayed parcel keys, retains physical order, and records omitted displayed keys. `load_notes` validates an optional bounded notes file: the correct subject/year, a purpose, nonfuture calendar dates, included parcel keys, time context, references, statements, and questions. References remain text and are never opened. `packet_data` deep-copies the organized facts, scoped history, selected comparisons, omissions, open questions, and notes into a separate model. It labels notes as user-supplied/unverified and leaves the complete source report untouched.

Eight tests in [test_evidence_packet.py](../tests/test_evidence_packet.py) cover exact source bytes, mismatched/corrupted reports, subset ordering and omissions, no source mutation, dated referenced notes and invalid contexts, unsupported property types, and the original 2024 filename. All four real reference reports passed input validation, including their prepared geometry and the commercial subject.

## Packet summary: [src/packet_view.py](../src/packet_view.py) and [templates/evidence_packet.html](../templates/evidence_packet.html)

`source_link` permits HTTP/HTTPS web citations and renders other references as escaped text. `render_packet_comparison` keeps each original physical rank, selected sale/price/date, physical inputs/differences, approximate distance, and unverified condition together. It lists differing or unresolved sale/current fields without explaining them as renovation. `render_packet_history` preserves each card's geographic scope, prose, coverage items, and safe source links. `render_packet_notes` distinctly labels dated observations as user-supplied/unverified and leaves their references as text.

`render_packet` fills a dedicated compact template, preserving subject facts, assessment year, selected-year sales coverage, future anomalies, explicit comparison omissions, method rules, history, notes, open questions, and separate source/retrieval dates. The template needs no external scripts, fonts, or images. Responsive styles support narrow screens; print styles target letter paper. The summary links to original supporting files and keeps historical credit/noncommercial licensing. It introduces no submission or valuation controls.

## Packet export: [src/build_evidence_packet.py](../src/build_evidence_packet.py)

`build_packet` freezes a checked source pair, validates an optional selected subset/notes file, renders the summary, and assembles reading instructions and a manifest. The manifest records byte lengths and SHA-256 identities of included files, comparison selections/omissions, source-input identities, notes status, and template identity. The original HTML/JSON and optional notes are copied exactly. Checksums detect file mismatches; they do not authenticate a publisher or verify claims.

Exports use a temporary staging directory, verify every archive member and manifest entry, then rename the complete directory into a new timestamped destination. Previous exports remain intact. `packet.zip` contains all packet files except itself; the manifest excludes itself and the ZIP to avoid circular file identities. `main` exposes `--report`, repeatable `--comparison-taxkey`, optional `--notes`, and `--output-dir`. No network or source refresh occurs.

Seven checks in [test_packet_export.py](../tests/test_packet_export.py) cover ZIP extraction and relative links, manifest reconciliation, exact original bytes, explicit subset omissions/original rank, escaped unverified notes, failed-render/invalid-notes preservation, archive-failure cleanup, versioned exports, unsupported subjects, and safe citation links. The complete suite now passes 109 tests across seventeen modules.

## Evidence packet verification and learning checkpoint

All 109 tests pass across seventeen modules. Complete real exports succeeded for 2024, 2025 and 2026 plus the commercial subject. Archive members, byte lengths, file identities, exact source copies, and unchanged source files reconciled for each export. The reference 2026 summary includes six comparisons; an explicit one-home subset retains rank three and lists all five omissions while shipping the full original audit.

Browser checks verified the full-report relative link, coverage/future-date labels, six comparison summaries, the rank-three record disagreement, historical scope/credit, supplied-note wording, and distinct source/geometry/archive/context-check dates. The final layout has ten source rows and no page overflow at 390 pixels. Packet-specific checklist wording accepts supplied unverified notes without claiming to update the original report. The viewport was restored after checks.

README, plan, data notes, source/method notes, Windows checkpoint, and learning guide now describe the implemented export and optional notes schema. The learning inventory now covers all 98 top-level Python source functions and the browser function/method inventory. At that checkpoint no new libraries, API keys, environment file, automatic PDF generator or submission service were introduced. The later notes editor is described below. Generated packets and working notes remain ignored local files.

## Notes editor contract: [docs/notes-editor.md](notes-editor.md)

The next layer replaces hand-editing notes JSON with a local form tied to a frozen report and its included parcels. It supports explicit import/download and optional browser drafts while retaining the existing notes schema, limits, and unverified status. The contract distinguishes a requested download from confirmed file storage and requires invalid imports or failed storage operations to preserve current work. There is no note submission or source-record editing.

## Shared notes validation and browser checks

`evidence_packet.py` now exposes `NOTES_SCHEMA`: required fields, observation fields, time contexts, text/list limits, and Python's trimming characters. `validate_notes` checks an in-memory document without changing it; `load_notes` reads original bytes and calls that same function. This lets both editor creation and packet export apply the authoritative rules. Version numbers now require actual integers, so JSON `true` is not accepted as version `1`.

[templates/notes_editor.js](../templates/notes_editor.js) begins with pure helpers: `utcToday`, `textLength`, `trimNotesText`, `hasExactFields`, `validCalendarDate`, and `validateNotes`. Dates are checked as real nonfuture UTC-calendar dates. Unicode code points and the shared trimming characters keep browser limits consistent with Python rather than counting emoji twice or trimming different whitespace. The module can be loaded by Node solely for pure validation checks; the editor itself runs in the browser.

Seven tests in [test_notes_validation.py](../tests/test_notes_validation.py) protect mutation-free validation, integer versions, calendar cutoffs, Python/JavaScript agreement across 30 documents, and controller/transfer behavior. [check_notes_editor.cjs](../tests/check_notes_editor.cjs) reads this invented corpus from standard input and returns validation results. It performs no browser automation or network calls. Node is optional on a user's computer; the four JavaScript-backed checks are skipped when it is unavailable. Python and the browser editor need no new packages.

## Local editor builder: [src/build_notes_editor.py](../src/build_notes_editor.py)

`editor_context` exposes only the real subject, selected year, allowed parcel labels with original physical ranks, shared schema, initial notes, and a draft identity scoped to the exact frozen report bytes and included parcel order. It supplies a real-subject empty document instead of asking users to repair the invented-ID example. Different source bytes or subsets produce different browser-draft keys.

`build_editor` validates a matching original report pair, selects the displayed set/subset, and optionally validates preloaded notes. It safely embeds JSON in an inert script block by escaping HTML delimiters, then includes the owned JavaScript inline. Exact report HTML/JSON and optional initial notes are copied alongside the editor. Files are staged, reconciled, and published as one new versioned directory. Old editors and source reports remain intact. `main` exposes report, subset, preload and output options without network access or new packages.

Seven tests in [test_notes_editor.py](../tests/test_notes_editor.py) cover real context/defaults, exact supporting copies, subset/rank isolation, context-scoped draft identities, hostile-text roundtrips without script breakout, invalid preload/script preservation, failed-write cleanup, and subject-only commercial notes.

## Notes form: [templates/notes_editor.html](../templates/notes_editor.html)

This self-contained page has fixed report context, purpose, dated observations, open questions, JSON import/download, and explicit browser-draft controls. Every input has a label, dynamic groups have legends, status/errors are announced accessibly, and layouts wrap for narrow screens. No form submits to a server. The page clearly distinguishes unverified observations, a requested download, and a browser-only draft. Embedded references are not fetched; the source-report links point to exact adjacent copies.

## Editor controller: [templates/notes_editor.js](../templates/notes_editor.js)

`validateDraft` permits unfinished purpose/date/context/reference/statement fields and temporarily over-limit text while keeping the correct schema, parcel set, list limits, real dates, and 2 MiB size cap. Download/import uses the stricter authoritative notes rules. This lets users keep unfinished work without pretending it is packet-ready. A separate pure draft corpus checks seven partial/invalid cases; the full suite passes 123 tests across nineteen modules.

`NotesEditor` owns the form state. `bindActions` connects explicit actions; `field` builds labeled DOM controls; `render` rebuilds groups after add/remove while input handlers update state without resetting the caret. User text is assigned only through values/text nodes, never `innerHTML`. `changed`, `isDirty`, `say` and `showErrors` track local changes, announce results and focus readable validation failures.

`downloadNotes` emits only schema-format notes JSON via a Blob download and states that browser saving still needs to complete. `importNotes` reads one explicitly chosen file (at most 2 MiB), checks its full context, and preserves current work on failure. Concurrent imports use tickets so an older read cannot overwrite a newer selection or draft restoration. `proposeReplacement` and `applyReplacement` require an in-page choice before replacing unkept edits or a form changed during the read with an import or saved draft.

`refreshDraftButtons`, `saveDraft`, `restoreDraft` and `deleteDraft` touch only this editor context's browser-storage key. They never auto-load, transmit, or alter source facts. Storage errors preserve the form, and deleting the only kept draft makes remaining edits unkept again. A saved-draft envelope records the context and timestamp; the downloadable JSON retains the existing packet schema. The constructor installs an unload warning for changes not matching the initial/imported/browser-draft copy. Download requests keep that warning active. Browser drafts are optional and do not replace portable JSON copies.

## Notes editor verification and current checkpoint

All 123 tests pass across nineteen modules. The JavaScript controller is exported to a Node test driver that uses isolated fake DOM/storage objects. It checks wrong-context import preservation, pending replacements, unfinished draft keeping, storage-failure preservation, restoring/deleting the correct draft kind, and the exact Blob JSON/filename prepared for download. That payload also passes through the real Python packet exporter and remains labeled unverified. These are code-unit checks, not browser file-selection tests.

Initial browser checks used invented parcels and synthetic notes. They verified add/remove controls, keeping versus replacing edits, partial draft save/restore/delete, required-field errors, valid download-request status and no page overflow at 390 pixels. No captured console warnings/errors were reported. File-chooser attachment automation repeatedly stalled; no end-to-end browser import is claimed. The synthetic test draft was deleted and a clean real-subject editor was opened separately. December 25 checks then confirmed saved downloads through packet export, as described below.

The learning guide inventories all 98 top-level Python functions plus seven browser helpers and sixteen editor methods. README, Windows checkpoint, plan, data notes, packet instructions and editor guide now explain the implemented workflow and that specific verification limit. Browser drafts remain explicit local copies; the existing packet schema and unverified status are unchanged.

[tests/check_notes_controller.cjs](../tests/check_notes_controller.cjs) is the isolated controller driver. Its fake nodes and storage exercise state transitions without controlling a browser. A captured Blob is parsed back into JSON, checked against the expected document/filename, then sent by the Python test through actual packet export. The remaining browser file-picker limitation is recorded rather than hidden by those unit tests. Final real editor generation also verified seven subject/comparison choices for each residential period and one subject-only choice for the commercial case, with exact unchanged reference copies.

## Saved notes transfer check: [docs/notes-transfer-checks.md](notes-transfer-checks.md)

The December 25 check confirmed an actual Chrome download on disk, including a dated synthetic observation, reference, emoji and literal markup. That saved JSON passed Python validation and packet export; the ZIP kept its exact bytes and the manifest identified them correctly. The summary escaped markup and kept observations unverified. Picker attachment automation still stalled, so that result is recorded separately instead of treating code-unit import checks as browser proof.

## Transfer fixes: [templates/notes_editor.js](../templates/notes_editor.js)

The transfer checks reproduced four failures before the fixes. A delayed import could overwrite a restored draft, or edits saved as a draft while the file was still being read. Restoring/applying a replacement now invalidates older import tickets. Each file read also remembers the form at its start; if that form changes during the read, the result requires an explicit replacement choice even when the newer work has been saved as a draft. This prevents a slow read from silently deciding which work wins.

Requesting a download no longer marks edits as kept. The page cannot observe whether the browser actually saved the file, so the leave-page warning stays active until a browser draft is saved or a valid saved file is imported. Download setup errors now show a readable message, preserve the form, and clean up any temporary link/object URL. [notes_editor.html](../templates/notes_editor.html) explains this behavior beside the download button so the extra warning is understandable.

## Transfer regression checks

[tests/notes_controller_fixture.cjs](../tests/notes_controller_fixture.cjs) centralizes the small in-memory DOM, storage and download doubles. It deliberately avoids a real browser; it can simulate read/storage/URL/click failures and inspect cleanup without accessing user files. [check_notes_controller.cjs](../tests/check_notes_controller.cjs) now reuses that fixture while retaining its original state-preservation and packet-payload checks.

[tests/check_notes_transfers.cjs](../tests/check_notes_transfers.cjs) runs seven independent scenarios: malformed/unreadable/wrong-context input, the exact 2 MiB boundary, out-of-order reads, restoring a draft during a read, saving newer edits during a read, unconfirmed-download state, and failed download setup/cleanup. [test_notes_validation.py](../tests/test_notes_validation.py) invokes each scenario with invented notes and reports its name on failure. These checks caught the four failures above before the controller was changed and pass after the fixes. The complete suite passes 123 tests across nineteen Python modules, including four optional Node-backed checks. No runtime dependency or notes-schema change was needed.

The editor/transfer guides now include a manual repeat checklist and distinguish observed Chrome downloads from the uncompleted picker check. README and the Windows checkpoint explain that existing generated HTML must be rebuilt after pulling browser-code changes. Size-limit messages now say “at most 2 MiB,” matching the tested inclusive boundary. The learning guide retains the complete 98-function Python inventory and seven-helper/sixteen-method browser inventory, with the revised transfer responsibilities explained.

## December 28 file-picker follow-up

[The transfer-check log](notes-transfer-checks.md) now records the native-picker attempt separately from the existing controller tests and saved-download proofs. A fresh preview worked, but Chrome's active focus changed during the native attempt and Codex's native-dialog surface was explicitly unavailable to computer use. No application change or successful picker claim was made from these observations. This keeps the learning record clear about what the tools actually verified while other project work continues.

## Windows notes encoding check

`tests/check_notes_transfers.cjs` now adds an eighth scenario using an actual Blob rather than a hand-written `text()` stand-in. It contains a UTF-8 byte-order mark and an emoji, as can occur in Windows-saved text. The standard Blob/File text decoder already handles that mark correctly; both initial and repeated imports preserve the expected notes. `test_notes_validation.py` runs this scenario with the existing transfer cases. No production workaround was necessary, and this remains a controller/decoder check rather than native picker proof.

## Local app service: [src/local_app.py](../src/local_app.py)

`LocalApp` connects browser actions to the already checked CLI builders. Its constructor records local report/snapshot/history directories. `data_status` verifies available snapshots and distinguishes ready, missing and invalid data without refreshing it. `search` returns bounded address matches and retrieval dates; it preserves ambiguous parcels rather than choosing one. `create_report` stages a new checked report pair, then publishes it under its own identifier so earlier reports stay intact.

`url` turns generated paths into encoded local links. `file_path` rejects traversal, hidden paths and symlink escapes, and serves only this app's generated output tree. `checked_report` additionally requires a validated original report pair within the app's report folders. `requested` checks the optional comparison-subset shape before the existing selection rules run. `create_editor` freezes that same report context in the offline notes editor. `create_packet` accepts an optional bounded base64 file payload, validates notes through the real exporter, preserves original file bytes in the ZIP, and removes temporary incoming notes after success or failure. It never refreshes source records.

[tests/test_local_app.py](../tests/test_local_app.py) checks ambiguous search, immutable report versions, failed-build cleanup, real editor/packet exports, exact UTF-8 notes bytes including an encoding mark, invalid notes/subsets, traversal/symlink rejection, and ready/missing/corrupt source states. These six tests use invented data. The service is independent of HTTP so its data guarantees can be tested without driving a browser or starting a network listener.

## Local HTTP interface: [src/serve.py](../src/serve.py)

`AppServer` binds only to `127.0.0.1`, carries the `LocalApp` service, and uses a lock to serialize builds while allowing the browser's other connections to proceed. `AppHandler.allowed_host` accepts only the expected loopback host/port. GET routes return local data status, bounded address search, the three owned app assets, or files through the restricted generated-file resolver. Directory listings, raw datasets, and arbitrary repository paths are not exposed.

POST routes build reports, editors and packets. They require a matching browser origin, bounded JSON bodies, and an explicit known action; foreign origins, chunked/unbounded bodies, malformed objects and unknown actions fail before a builder runs. `send_json` and `send_bytes` return declared content types, no-cache/no-sniff headers, and ZIP attachment names. Missing data gets a setup message rather than a successful empty report. `main` supplies the port and optional local data directories, prints the address, and stops with Ctrl+C. This is a local development app, not an internet-facing deployment server.

Six checks in [tests/test_serve.py](../tests/test_serve.py) exercise actual handler methods with in-memory requests: host/origin boundaries, size/type/encoding limits, route dispatch, readable failure, exact query handling, and the restricted file resolver. They open no listener and do not substitute for the browser checks that follow once the interface exists.

## Browser app page: [templates/app.html](../templates/app.html)

The page turns the CLI sequence into three visible steps: choose an exact address/parcel and annual sales period; open its frozen report and prepare notes/packet outputs; inspect local source coverage and dates. Matching-address ambiguity, partial-year coverage, optional supplied notes and unverified status are explained where the user acts. Links open the unchanged full report/audit and newly generated supporting tools. Setup commands remain available for missing local snapshots; no source refresh happens just because the page opens.

## Browser app layout: [templates/app.css](../templates/app.css)

The app uses a restrained paper/red/green palette, readable source cards, visible focus outlines, and wrapping controls. Desktop results keep address and parcel details beside the build action; narrow screens stack them and the notes/packet panels. Labels, status regions and hidden-state rules support keyboard and screen-reader use. There are no downloaded fonts, images, or new UI libraries.

## Browser app interactions: [templates/app.js](../templates/app.js)

`ui`, `announce`, `request` and `work` provide element lookup, readable status/errors, JSON requests and one active operation at a time. `link` restricts output links to generated app files; `paragraph` assigns text rather than interpreting source strings as markup. `showData` displays verified source states, row counts, publication/retrieval dates and annual coverage. `buildReport` creates a new frozen report and clears notes/output controls when its context changes. Search results retain every returned parcel choice and never automatically select an address match.

`showNotesSelection` explains which optional file will be used. `notesBytes` checks the size and base64-encodes the original bytes in bounded chunks, so a packet retains the exact uploaded file rather than a reserialized approximation. Event handlers build an offline editor or validated packet for the current report and show direct result links. Errors preserve the current report and previous successful output links. The app submits notes only to the local Python process when a packet is explicitly requested; it sends nothing to an outside service. JavaScript syntax checks and all 135 Python tests pass before browser integration checks.

## Snapshot revisions: [src/snapshot_changes.py](../src/snapshot_changes.py)

`load_snapshot` in `download_properties.py` now accepts an optional explicit immutable snapshot ID. The same contract, checksum, column, row-count and annual-coverage checks apply, and reading an old version never changes `latest.json`. Existing two-argument callers retain their original behavior.

`indexed_rows` rejects duplicate or malformed source identities instead of losing a row in a dictionary. `compare_snapshots` verifies two versions of the same pinned dataset, partitions added/removed/changed/unchanged rows, and retains complete before/after records and the fields that changed. Property records match parcel taxkeys and ignore API row renumbering. Sales rows match API IDs within one annual resource; publisher replacement may reassign those IDs, so differences are explicitly not authenticated transaction revisions or sales occurring today. Both input hashes, source dates and retrieval times remain in the audit.

`save_changes` stages a new versioned JSON audit. `main` exposes dataset, before/after IDs and local input/output paths without network access. Five tests in [test_snapshot_changes.py](../tests/test_snapshot_changes.py) reconcile both row totals, preserve repeated-parcel sales, keep future dates for audit, distinguish price revisions from identity, reject corrupt/ambiguous history, retain the latest pointer, and keep previous comparison exports. This is the foundation for checking new snapshots without rewriting old evidence packets.

## Explicit refresh in the local app

`LocalApp.refresh` now acquires one explicitly selected supported source with the existing verified downloader. When there is a previous local version, it writes the complete reconciled comparison; a first acquisition is labeled as such rather than calling every row a new sale. The app returns the audit link and counts, refreshes its displayed coverage, and tells the user to build a new report to use the newer source. Existing reports, notes contexts and packets remain frozen. The HTTP route uses the same origin/body/build-lock rules as other writes.

The page adds a clearly labeled source selector and download/compare action. Its result distinguishes source-row additions, removals and revisions, repeats the event/publication/retrieval distinction, and links the full audit. `showData` can refresh coverage without overwriting the action's final status. The new service regression uses real tiny snapshot downloads and comparison exports, then verifies a failed acquisition preserves the previous pointer, report and audits. Browser attachment remains a separate tool limitation.

## National benchmark snapshots: [src/mortgage_rates.py](../src/mortgage_rates.py)

`PageText` collects source-page text while excluding scripts/styles. `parse_pmms` requires exactly one labeled publication date and one explicitly labeled rate for each 30-year and 15-year fixed term. Impossible/future dates, missing/ambiguous labels and invalid percentages fail rather than being guessed. `fetch_pmms` reads only Freddie Mac's official HTTPS page with trusted certificates, a timeout and a bounded response. The actual December 28 source parsed its December 24 publication successfully.

`download_pmms` preserves the unchanged original page, its checksum, parsed dated values, attribution and retrieval timestamp in an immutable local snapshot. It advances the pointer only after validation. `load_pmms` verifies the original bytes and reparses the values before exposing a cache; a normal run reuses checked local data, while `--refresh` requests another version. `main` supplies that CLI. Four tests in [test_mortgage_rates.py](../tests/test_mortgage_rates.py) cover visible versus script values, date/value/structure failures, corruption, previous-cache preservation and immutable versions using invented percentages.

`LocalApp.rates_status` distinguishes missing/invalid/ready context and flags a saved release older than two weeks. `refresh_rates` accepts no address or borrower data and explicitly checks the official national benchmark. The page shows its publication and retrieval dates beside separate 30-year/15-year percentages, attribution and a source/methodology link. It clearly states that no current neighborhood quote feed is connected. The benchmark does not change report comparisons, notes or packet facts. The HTTP route applies the existing local-origin and build-lock checks. All 145 tests pass at this checkpoint.

## Map context and reopening reports in the app

`LocalApp.prepare_context` verifies that the chosen report still matches the current source hashes, downloads/reuses the official historical archive and exact subject/displayed-comparison parcel shapes, checks source hashes again, and publishes a separate rebuilt report. If source data changed, it requires a new report first. Previously completed geometry queries may remain cached after a later failure; the previous report remains intact. No guessed historical grade or condition value is introduced.

`describe_report` supplies one consistent browser context for both newly built and saved reports. `library` offers the ten most recent app report pairs only after shared validation, counts invalid pairs visibly, and excludes staging/symlink folders. The page can reopen these frozen reports after a reload. `displayReport` resets notes/editor/packet controls when context changes and keeps the selected year aligned; it respects reduced-motion preferences when scrolling. The map-context control explains that it downloads data and keeps a new version.

Three additional service tests verify frozen-comparison geography preparation and changed-source rejection, library validation/exact old bytes, and a missing versus dated national benchmark that accepts no borrower/address data. There are now ten service tests. HTTP routing covers the new read-only library and explicit context-preparation action under the existing local-origin checks.

## Optional periodic checks: [src/update_worker.py](../src/update_worker.py)

`UpdateWorker` is enabled only by the server's `--check-updates-hours` option, bounded to 1–168 hours. Its constructor creates an interruptible stop event and readable status. `check_dataset` checks the official catalog first and skips a full download when its timestamp is unchanged. It labels that as an unchanged catalog, not proof of unchanged content. A missing/changed source is acquired and reconciled through the same explicit refresh service. Previously future-dated sales are retrieved again when the calendar cutoff reaches them, even if the catalog timestamp is unchanged, so an old frozen retrieval date is not silently relabeled.

`run_once` checks MPROP, the pinned active 2026 sales resource and the national benchmark independently under the shared build lock. A failed source remains visible while other checks proceed; it never becomes an empty successful dataset. `run` checks at startup, then waits on the stop event between cycles. The server signals that event on shutdown. This is an in-app process, not an OS task or Codex reminder, and it runs only while the local server is running. It does not rebuild frozen evidence automatically or imply a live transaction feed.

Six tests in [tests/test_update_worker.py](../tests/test_update_worker.py) cover unchanged-catalog skips, changed/missing sources, partial failure, stopping, interval bounds, and a previously future sale whose cutoff has advanced. They start no threads or network calls. The browser displays enabled state, interval, last completed check and per-source failures, and polls local status once a minute only when periodic checks are enabled. It does not itself contact publishers.

## Cross-platform checks: [.github/workflows/checks.yml](../.github/workflows/checks.yml)

The workflow runs on pushes and pull requests with read-only repository permissions. It checks out a fresh copy, installs Python 3.13 and Node 24, installs the pinned Python requirements, checks both browser scripts, and runs the entire isolated suite on Linux and Windows. Node enables the optional browser-validator/controller checks; it is still not needed to run the app. UTF-8 mode makes test text handling consistent across the runners. Tests use invented data rather than downloading city datasets or sending notes anywhere. There is no deployment or scheduled publisher ingestion in CI. A workflow definition is not itself proof of a successful Windows run; record the actual result separately.

## Local release documentation checkpoint

[docs/local-app.md](local-app.md) now gives a complete Windows/Mac startup and address-to-packet workflow, local file locations, source refresh/periodic-check rules, national benchmark scope, and the exact observed browser/code verification limits. [docs/release-status.md](release-status.md) separates the usable local release from the broader product's remaining native-picker, live-source, review, hosting and research requirements. Official DOR/PMMS links support the source-access distinctions; no account, paid provider or public deployment was chosen.

README, plan, Windows checkpoint, data notes and product vision now lead with the implemented app instead of describing it as future work. The learning guide inventories all 108 top-level Python functions, all 30 Python class methods, eleven app helpers, seven notes-editor helpers and sixteen notes-editor methods. It traces the HTTP/service/export path and explains classes, request formats, original-byte transport, locks and the interruptible worker. The app stylesheet is expanded into readable rules for study. Cross-platform CI passed on Linux and Windows at the app checkpoint; native OS browser/picker checks remain separate.

Final browser checks also exercised an actual periodic-mode startup cycle and its visible completed status. The expanded 390-pixel page retained no horizontal overflow. A handler regression now checks disabled versus enabled/partial worker status without enabling network work from a GET request. The full local suite is 155 tests across twenty-four modules. External data/picker and public-deployment limits remain explicit in the release log.

The final 155-test code checkpoint also passed GitHub CI on both Windows and Linux. A clean archive of committed files passed the same suite and correctly exposed missing-data setup states. The original browser-generated packet's manifest and frozen report bytes still reconciled after later refresh/context work. See [the release verification record](release-status.md) for the observed run link. The remaining picker test is being handed to the user because computer use explicitly cannot access the native Codex file dialog.

## Paste notes through the same guarded import

The resumed picker page still displayed its initial ready message, zero observations and the original synthetic edits. That observation does not establish whether a file was opened elsewhere; it means no import reached this form. `templates/notes_editor.html` now labels the file control “Import notes file” and explains that opening a JSON document in another app is a separate action. A collapsible “Or paste notes JSON” area provides a direct alternative for a complete JSON document.

`NotesEditor.importPasted` in `templates/notes_editor.js` wraps explicit pasted text in a UTF-8 Blob and passes its size/decoder into the existing `importNotes` path. It introduces no second schema or bypass: byte limits, subject/year/parcel checks, asynchronous tickets and replacement choices stay shared. Imported strings still enter the form as text only. `bindActions` connects the explicit paste button; simply typing in the import box does not replace form notes.

The ninth scenario in `tests/check_notes_transfers.cjs` covers Unicode/BOM decoding, retaining edited work pending a choice, applying/repeating an accepted paste, malformed/wrong-subject/oversized text, and a paste superseding a delayed file read. `test_notes_validation.py` runs it with the other transfer cases. The native-picker result remains unverified separately; this is a real alternative input path, not a claim that native selection succeeded.

## Pasted notes in evidence packets

`templates/app.html` adds an optional collapsed JSON text input beside the file control and explains the choice: selecting a file preserves its original bytes; pasting creates a new UTF-8 notes copy. The clear action and report-context reset clear both inputs. `showNotesSelection` reports file, pasted text, no notes, or conflicting inputs. `notesSource` rejects simultaneous file/text inputs and supplies the chosen File/Blob to the existing bounded `notesBytes` encoder. Python still validates the same context and schema before publishing anything.

The app script now exports those two pure transport helpers for Node while attaching browser actions only when a document exists. `tests/check_app_notes.cjs` checks empty input, conflict rejection, exact file bytes including BOM/CRLF, Unicode pasted bytes, and the 2 MiB boundary. A new optional Node-backed test in `test_local_app.py` sends both resulting payloads through the actual Python exporter and checks the exact ZIP bytes and unverified labels. This is a fifth optional Node-backed method; the app still requires no Node runtime. The stylesheet gives the JSON box readable, resizable text without changing the report content.

## Readable invalid-document errors

`evidence_packet.load_notes` now identifies malformed JSON/encoding with a direct notes-specific message before running the unchanged schema/context validator. The browser packet check exposed a raw parser message that did not explain which input needed correction. Valid source bytes are still retained exactly. The existing app preservation test now includes malformed JSON and undecodable bytes, checks the readable error, and confirms the prior packet remains the only completed export.

## Browser proof and teaching checkpoint for pasted notes

The separate synthetic browser workflow passed both preservation choices, repeated pasted imports and malformed/wrong-subject/wrong-year/excluded-parcel rejection. Its actual in-app JSON download matched the pasted packet's 520-byte notes exactly, including Unicode and literal markup. ZIP bytes and the manifest identity reconciled; invalid packet text preserved old links and created no extra packet. Both controller and packet source paths were exercised through real UI controls, while native file selection remains unverified.

The editor/app guides, transfer log, release record, README and Windows checkpoint now explain the text alternative and distinguish original file bytes from a newly pasted UTF-8 copy. The learning inventory adds `NotesEditor.importPasted` and `app.js`'s `notesSource`. Source function counts remain 108 Python functions and 30 Python methods; the browser inventory now covers twelve app helpers, seven notes-editor helpers and seventeen notes-editor methods. No package or notes-schema change was introduced.

## Historical local rates: [src/local_mortgage_rates.py](../src/local_mortgage_rates.py)

This separate analytical branch reuses the audited 2024 Milwaukee County home-purchase baseline, then selects originated, conventional, conforming, one-unit, 360-month fixed-rate records with affirmative non-amortizing-feature exclusions. The fixed-rate `intro_rate_period=NA` interpretation follows the CFPB 2024 reporting chart; exempt fields are not converted to a product classification. First-exclusion counts and rejected product values remain visible.

`reported_rate` distinguishes actual zero from missing, exempt, NA and nonfinite/out-of-range values. The project quality range is 0–100 percent, explicitly recorded rather than claimed as an official reporting rule. `summarize_group` calculates unweighted means/medians only at the selected minimum reported-rate count. `summarize_local_rates` reconciles county, reported-tract and unlocated counts, hashes the raw input before/after reading, and exports no application-level rows. Low-count estimates are absent from both the displayed table and its summary JSON.

`build_local_rates` publishes a new immutable summary and checksum pointer only after validation. `load_local_rates` verifies those bytes, the fixed cohort identity and the matching raw input; stale inputs require a rebuild. `main` exposes input/output/minimum controls without downloading data. Eight tests in [tests/test_local_mortgage_rates.py](../tests/test_local_mortgage_rates.py) cover product/outcome rules, geography reconciliation, means/medians without balance weighting, missing/exempt/zero states, inclusive thresholds, source-change preservation, corruption and no individual-field output.

## Historical rates in the local workspace

`LocalApp.local_rates_status` verifies the saved historical summary against its checksum and current raw HMDA input, distinguishing missing data from stale/corrupt results. `build_historical_rates` accepts no year, tract, borrower or arbitrary input path from the browser: the product/year are fixed and the local raw path is an explicit server configuration. A rebuild reads local data only. The server adds the same-origin historical-build route and optional `--hmda-file`/`--local-rates-dir` CLI paths. Service tests use isolated paths so they never read the real downloaded data.

The page separates 2024 Milwaukee County tract rates from the current national benchmark. It shows the county product count, reported-rate count, mean/median, minimum and source year, plus a tract-ID filter and at most twenty rows at a time. `renderLocalRates` inserts only text, preserves count/no-data states and never displays a suppressed estimate. It does not name neighborhoods or infer a selected parcel's tract. Definitions explain product selection, missing/exempt handling, record weighting and unadjusted borrower/points differences. The table scrolls within its container at narrow widths.

A service regression checks missing-input guidance, a valid fixed-year build, rejection of year overrides and refusal to display a summary after its raw input changes. All 165 tests across twenty-five Python modules pass at this checkpoint. The real local calculation uses 31,163 source rows, preserves the 7,783 baseline decisions, selects 4,380 product records with reported rates, and reconciles 287 reported tracts with no unlocated product records. At the minimum of twenty, 96 tract estimates display and 191 remain low-count. These are calculations from the local 2024 file, not current quote observations.

## Historical aggregate audit export

The historical build now copies the checked aggregate summary byte for byte into a new app output folder, and `local_rates_status` links it only when the exported bytes still match the verified derived cache. The browser offers “Read historical-rate audit” beside the county result. The audit contains definitions, exclusions, counts, source identity and suppressed/eligible aggregate estimates, never application rows. The service regression verifies the exact copy. [docs/historical-local-rates.md](historical-local-rates.md) records the fixed product, official coding sources, units, threshold, reference calculation and limits.

## Historical-rate learning checkpoint

The new method guide and README/plan/app/Windows/data/release notes now describe the implemented fixed 2024 product and keep it distinct from current PMMS, local quotes and the denial-rate denominator. The learning inventory covers 114 top-level Python functions, 32 Python methods, thirteen app helpers, seven notes-editor helpers and seventeen notes-editor methods. The full suite passes 165 tests across twenty-five modules. Real browser checks confirmed the twenty-rate boundary behavior, tract filtering, no-match clearing and a 390-pixel page with the wide table contained inside its own scroll region.

The final historical-rate checkpoint passed Windows and Linux CI with all 165 tests. The app's visible audit link resolves to an exact copy of the checked summary; reference source/count totals reconcile and all 191 suppressed tract estimates remain absent. The plan's lead now describes the implemented app/periodic checks rather than leaving an outdated statement that automatic checks are future work. The remaining source-access, review and hosting work stays explicit.

## Daily transfer source and date checks

`src/property_sources.py` adds a separate `conveyances` selection from the pinned daily MPROP resource. It requests parcel/address/date/type fields only. Existing property snapshots keep their exact old schema, so old frozen reports remain readable. Owner names, mailing addresses and transfer fees are omitted. A fee is not used to estimate a price.

`src/conveyances.py` reads the latest conveyance observation for each parcel. `conveyance_date` accepts explicit ISO calendar dates or the API's midnight timestamps; it never guesses a century from a legacy four-digit value. `read_conveyances` retains raw date/type values and refuses duplicate parcel identities. `profile_conveyances` partitions every row into accepted, missing, invalid or future dates at a frozen retrieval cutoff, counts months/codes and retains anomaly examples. `watch_rows` filters locally by address/taxkey and sorts by month then parcel, with bounded results. The official dictionary documents month precision despite the API's full dates, so the display must not claim a confirmed transaction day. Unknown conveyance codes stay raw.

`src/download_properties.py` stores that profile before publishing the immutable snapshot and recomputes it when loading, catching changed coverage audits. `src/snapshot_changes.py` matches transfer revisions by taxkey, ignoring API row renumbering; changed dates/types may be corrections rather than new transactions. The first snapshot is a baseline, not a batch of new sales.

`tests/test_conveyances.py` uses invented records for strict dates, future exclusion, reconciliation, month sorting, search bounds, raw unknown codes, audit tampering, duplicate preservation and taxkey-based revisions. The local-app status expectation includes the new optional source. No dependency, key or `.env` change is needed.

## Transfer watch in the workspace

`LocalApp.transfer_watch` in `src/local_app.py` reads one verified immutable snapshot and returns at most twenty matching observations, the frozen date profile and separate source/retrieval timestamps. Missing/corrupt data stays explicit. Reads do not download. An acquisition older than two days gets a local-cache age notice; this is not a measured publication lag. `refresh` attaches the checked transfer profile to its existing versioned change audit, including a clearly labeled first baseline. It never updates an existing report or adds transfers to priced comparisons.

`src/serve.py` adds the read-only `/api/transfers` route, accepting one optional address/parcel filter and rejecting duplicated/extra parameters. `src/update_worker.py` includes conveyances in the existing opt-in publisher checks. If an excluded future date has arrived, it acquires a new snapshot with a new cutoff even when the catalog timestamp is unchanged. Otherwise, unchanged catalog metadata avoids another full acquisition. The property and transfer selections are separate checked snapshots of the same public resource.

`templates/app.html` adds the transfer panel, filter, explicit refresh and raw-code dictionary reference; the general source selector includes transfers too. `templates/app.js` labels the new source correctly, renders months/counts/unknown codes through text nodes, bounds the table, clears old results on empty/missing states, and connects refresh to the existing audit route. `showTransfers` is the fourteenth named app helper. The table reuses the existing responsive scroll container; no new styling dependency was needed.

Service and HTTP tests cover a missing source, real synthetic acquisition/audit, bounded results, future exclusion, corruption, read-only filtering and ambiguous query rejection. The worker regression checks cutoff advancement for transfer dates and independent failure handling across the expanded source list. The suite now passes 173 tests across twenty-six modules.


## Transfer source and learning checkpoint

`docs/live-transfers.md` records the pinned owner-free contract, the dictionary/API precision mismatch, strict unsupported-date policy, raw unknown codes, snapshot/change semantics, Windows commands and observed counts. `README.md`, `PLAN.md`, the app/resume/release guides and `data/README.md` now distinguish the implemented daily latest-conveyance watch from remaining complete priced-event ingestion. `docs/learning-guide.md` inventories every new function/method and walks through filter versus acquisition paths, duplicate detection and frozen cutoff behavior. No data or generated report was added to Git.

The full real source contains 159,950 distinct parcels: 156,195 accepted dated observations, 3,752 missing dates, two unsupported non-midnight timestamps and one future date. Its latest accepted month is December 2026. A real browser refresh saved another immutable version and reconciled all parcels unchanged; exact-parcel/no-match/future exclusion and narrow-screen containment passed. All three existing app report pairs still verified. The code suite passes 173 tests across twenty-six modules and both Windows/Linux jobs passed [the transfer-watch CI run](https://github.com/henryrio08/the_red_line/actions/runs/52413775749). The source inventory is 118 top-level Python functions, 33 class methods and fourteen app helpers; notes-editor counts are unchanged.

## Recent sale-price source research

`docs/sale-price-sources.md` records actual browser checks rather than assuming that all official property sources update together. The city assessment search exposes December priced records and a sale-history view with a legal reference; this is a newer lookup source than the project's annual file. The guide distinguishes parcel IDs from internal account IDs, blank prices from zero, and an observed current record from a verified live feed. It records the pending state-search disclaimer approval and the conditions still needed before automatic acquisition. No owner/grantor names, downloaded source data, dependency or application behavior changed in this research checkpoint.

## Public state XML import: `src/import_retr.py`

After explicit disclaimer approval, the DOR public search returned current records and generated actual XML reports plus its public export XSD. This is a supported manual acquisition route, distinct from vendor web-service credentials. CSV was not selected because its own dialog warns it retains only one parcel per return. The schema and both real exports remain outside Git.

`field` requires one selected leaf instead of silently choosing among duplicate values. `source_date` parses the published MM-DD-YYYY form and retains missing/invalid/future states at a frozen import cutoff. `source_amount` uses Decimal strings to separate positive, zero, missing and invalid prices; estimated value is kept separately and never substituted. `parse_export` bounds the UTF-8/XML input, rejects DTD/entities and unexpected source structure, retains complete parcel lists and source classification codes, and omits all names, mailing addresses, agent/preparer and financing fields. County code 40 and municipality 251 define the observed city scope; other parcels are retained inside a return so its whole price is never silently allocated to the city parcel alone.

`import_export` writes a new selected snapshot and checksum pointer after validation, retaining the original XML hash and importer-declared selection. It records import time separately from unverified download/publication time. It does not copy owner-bearing XML. `load_import` checks that selected data still matches its pointer; `select_records` offers bounded city matches with accepted dates while keeping whole returns intact. `main` provides explicit Windows-compatible input/output/scope controls. Duplicate county/document groups or parcels fail for review; the public export has no verified amendment identity, so the importer does not merge them or claim a new-event ledger.

`tests/test_retr_import.py` adds nine synthetic checks for observed structure, privacy projection, date/price states, no value substitution, whole multi-parcel price, duplicate/ambiguous fields, unsupported XML/entities/size, immutable failure preservation, checksum/path checks and bounded filters. A state/city match showed the same price but conflicting dates; source research now records that conflict instead of treating the city date as authoritative freshness. These selected records remain separate from annual physical comparisons.

## Imported prices in the local app

`LocalApp.state_prices` in `src/local_app.py` verifies the selected import and returns a bounded filter result with its declaration, import cutoff and source hash. The default import folder follows that app's own reports folder, so isolated tests/computers cannot read the development cache by accident. A configured external cache gets no generated-file link; the default owner-free selected audit can be opened through the existing restricted output route. Missing/corrupt imports stay explicit. No browser request triggers a state download.

`src/serve.py` adds a read-only `/api/state-prices` filter route and optional `--retr-dir` configuration. The HTTP query cannot supply an import file or filesystem path. `templates/app.html` separates the manual state-price panel from daily transfer observations and annual comparison reports; it explains XML acquisition and Windows import, the state disclaimer, selected scope and whole-return prices. `templates/app.js` adds `showStatePrices`, the fifteenth app helper. It shows both source dates, price states, all parcel identifiers/addresses and raw method/review codes through text nodes. A request ticket prevents a slower previous read from replacing a newer filter. The script reads saved imports locally; the periodic worker is unchanged.

`templates/app.css` gives the wider price table its own scrolling width and wrapping cells. The service regression checks missing data, a real synthetic import, exact selected-audit bytes, declared selection, whole-return price scope, corruption and refusal to expose files outside app outputs. The route regression checks default/empty/document filters and rejects duplicate parameters or arbitrary input paths.


## Reported-price learning and source checkpoint

The source guide and Windows import guide now distinguish the city's recent lookup from DOR's public XML report, document the user-approved disclaimer, record actual export/schema identities and preserve the matched price's conflicting dates. The XML EstimatedValue field is labeled separately as the source detail's value subject to fee, not an appraisal. README, plan, resume/app/release notes and data notes explain the manual selected-import route and keep automatic access/amendment/reuse questions open. The learning guide inventories all eight new importer functions, `LocalApp.state_prices` and `showStatePrices`, with examples tracing whole-return scope and parser/pointer behavior.

All 184 local tests pass across twenty-seven modules. The importer code passed GitHub CI before the app extension. A real imported December report displayed its price, conveyance/recording dates, parcel and exemption flag; exact-document and empty-result filters passed, the selected audit remained owner-free and the wide table stayed contained at 390 pixels. All three earlier frozen report pairs still verified. Source files and selected output remain outside Git. The complete source inventory is now 126 top-level Python functions, 34 class methods and fifteen app helpers, with the existing seven notes helpers and seventeen notes-editor methods unchanged.

The complete price-import/app checkpoint also passed all 184 tests in both Windows/Linux jobs in [GitHub run 52603196882](https://github.com/henryrio08/the_red_line/actions/runs/52603196882). All 237 local documentation links resolve, every source function/method is inventoried, and the final browser reload displays the real selected return with its two dates and exemption flag. This final documentation-only entry saves those observed checks.

## Automatic local state-price intake and observation history

`src/import_retr.py` extracts its existing review-label logic into `review_flags`. The XML parser keeps exactly the same output, while accumulated observations can recalculate future-date labels at a new frozen cutoff without treating a calendar change as a source amendment.

`src/retr_history.py` introduces a separate immutable history alongside manual selections. `record_signature` compares selected source content while ignoring derived cutoff labels and parcel ordering. `merge_observations` accumulates overlapping county/document groups and all distinct observed versions. It never elects a current price from filename/mtime order and never deletes a record because a partial export omits it. `history_records` exposes every version with its frozen date labels and an unresolved-conflict flag. Source hashes and first-observed times describe local observations, not legal transaction/version authentication or download/publication times. `save_history` stages a separate checked JSON and atomic pointer; `load_history` rejects changed bytes or malformed pointers before an update can extend them.

`src/watch_retr.py` adds automatic processing of completed local public reports. `fingerprint` rejects links/nonregular files; `stable_bytes` checks the same bounded file before, during and after reading. `StatePriceWorker` watches only the explicitly configured folder and known report filename pattern. It waits for two identical file checks, ignores partial/unrelated downloads, reuses validated byte identities and limits processing to twenty-five new reads per pass. Existing manual selected data can seed the accumulated history. Per-file errors stay visible while other valid files proceed; corrupt/missing saved-history pointers stop replacement instead of discarding previous observations. Its own interruptible interval is independent of daily publisher checks and uses the same app build lock.

`tests/test_retr_history.py` checks overlap/replay, unresolved conflicting prices, no missing-row deletions, calendar advancement, parcel ordering and immutable integrity. `tests/test_retr_watch.py` checks automatic intake after stable scans, restart deduplication, manual seeding, removed source retention, interrupted/bad downloads, conflicts, symlink and unrelated-file exclusion, failed-publication retry, processing bounds, missing folders and shutdown. These are local-intake checks; they do not establish automatic downloading from DOR. The state route still presents its agreement in a fresh session, and documented remote web-service access requires provider authorization. No agreement, credential request, paid service or outreach was automated.

## Automatic intake in the running app

`LocalApp.state_prices` now prefers checked accumulated history after intake has been used, while preserving the original manual-selection view before that. Every conflicting source variant is displayed and flagged. Missing/corrupt automatic history stays invalid rather than silently falling back to an older unrelated selection. The complete owner-free history audit remains inside the restricted app-file route.

`src/serve.py` adds opt-in `--state-price-inbox` and bounded `--state-price-check-seconds` options, starts/stops the separate `StatePriceWorker`, and exposes its read-only `/api/state-price-intake` status. The daily publisher worker and price intake share the existing build lock but keep independent intervals. Reading status cannot enable intake or configure filesystem paths. `tests/test_serve.py` verifies disabled/partial states with remote downloading explicitly false; `tests/test_local_app.py` verifies both conflict versions, the full audit and no silent fallback after history damage.

`templates/app.html` explains automatic intake of saved reports and its Windows startup flag. `showStatePrices` distinguishes one manual selection from accumulated source groups/versions and keeps prices and both dates visible. The sixteenth named helper, `showPriceIntake`, shows pending/error/check states and refreshes the price view when a new checked history appears. A five-second local-status poll does not query DOR or repeatedly reload full property datasets. It avoids overlapping polls and retains the existing price-query ticket protection. All incoming labels remain text. Error statuses are ordered first within the bounded status list so a long list of successful files cannot hide the visible failures.

## Automatic-intake verification and status refinements

The real app accumulated the two checked public XML exports automatically. A separate synthetic browser app then updated from one to two groups without reload/import/refresh actions, retained checked rows while another XML was malformed, and recovered into an explicitly unresolved price conflict when that file was fixed. Both price versions remained visible; no newest-file winner was chosen. Narrow-screen containment and console checks passed. Invented inputs remained isolated from the real app.

`watch_retr.py` now clears published/change indicators when a top-level scan or write fails, reports an error count and retains previous history metadata as last verified context. The watch tests assert that a failed publication cannot inherit a successful publication flag from an earlier check. The page calls variants “observed variants” to avoid implying authenticated amendment versions, and its frequent intake clock is plain text rather than a repeated live-region announcement. [The automatic-intake guide](automatic-prices.md) records startup, limits, history semantics, actual verification and the unresolved remote-download boundary.

## Automatic-intake learning checkpoint

README and the plan/app/resume/data/source guides now describe the new startup flag and separate local intake from remote acquisition. The manual XML guide explains how accumulation coexists with original selected imports. The complete learning guide inventories the shared review function, five history functions, two stable-file helpers, four worker methods and `showPriceIntake`, with examples for duplicates, partial selections and unresolved variants. The inventory is now 134 top-level Python functions, 38 methods and sixteen app helpers. All 200 tests pass across twenty-nine modules; both Windows/Linux jobs passed [the intake app checkpoint](https://github.com/henryrio08/the_red_line/actions/runs/52643310638). Data and generated audits remain ignored.

The final status/guide checkpoint passed all 200 tests in both Windows/Linux jobs in [GitHub run 52644342442](https://github.com/henryrio08/the_red_line/actions/runs/52644342442). All 249 documentation links resolve; source-symbol coverage remains complete. The final browser reload showed two real observations and a healthy fifteen-second local intake interval. The synthetic server was stopped, the real app retains its daily publisher checks, and the remote-download requirement remains explicit. This documentation-only entry saves the observed result.

## DOR remote-download investigation

`docs/dor-downloads.md` saves the downloaded official developer package's identity, inspected retrieval operations, source dates and remaining implementation requirements. Its key finding is that the credentialed retrieval service needs an already known receipt or county/document number and returns one return; it does not document a date-window discovery feed. The guide also distinguishes service XML from the public report format already accepted by `import_retr.py`. Their shared namespace is insufficient to make their different roots/fields interchangeable.

This file is necessary so the next coding session starts from verified service behavior rather than another assumed anonymous API. It records the separate public agreement and registered PAD limitations, without claiming automated access is forbidden or that no other service exists. No production request, agreement acceptance, registration or outreach occurred. No application code or configuration was changed in this checkpoint because an available repeatable acquisition route has not been established. The existing local watcher remains useful but is not described as a remote downloader.

README now links the result where users start the price workflow. `docs/automatic-prices.md` and `docs/sale-price-sources.md` distinguish the verified local intake from this narrower acquisition gap. `docs/next-session.md` puts the remaining source requirement near the startup instructions so later work does not repeat the same investigation. `PLAN.md` and `docs/release-status.md` retain the unfinished remote milestone. `docs/learning-guide.md` teaches discovery versus retrieval and why a shared XML namespace does not prove format compatibility. These documentation changes add no new commands or source functions.

Verification checked all 259 local links across 25 Markdown files, paired code fences, all three saved source hashes and whitespace. The application test suite was not rerun for this documentation-only change; the earlier 200-test result stays attributed to its code checkpoint.

## Public monthly-download lead

`docs/dor-downloads.md` now records an external project's documented browser-based monthly RETR downloader as a lead for direct DOR verification. It explicitly distinguishes that project's claims from observed DOR behavior and saves the pending agreement confirmation. It also identifies the current importer's exact filename, size, return-count and parcel-scope checks that a real monthly file must be tested against. This keeps future implementation grounded in an actual source response; no new dependency, downloader or broader input acceptance is claimed at this stage.

## Approved historical-download inspection

`docs/dor-downloads.md` now replaces the pending agreement checkpoint with direct observations from the owner-approved DOR historical page: visible years/month availability, statewide scope, the CSV parcel limitation, the complete XML option and actual schema/documentation controls. It records the stalled download observer separately from the recovered request that produced a partial download. This distinction matters because a click, a partial file, a completed file and a validated import are different evidence. The source's exact monthly date meaning and final XML compatibility remain checks for the finished file; no API endpoint or publication schedule is inferred.

## Optional property use in real monthly exports

`src/import_retr.py` now accepts an absent `PropertyUseType`, as allowed by the checked public export XSD (`minOccurs="0"`). It preserves an empty selected value and adds a “property use not reported” review flag; it does not infer a residential use or discard the return. Repeated or structured values remain invalid. This fixes the three otherwise rejected city returns discovered while inspecting the actual November statewide XML. Prices, dates and complete parcel lists retain their existing rules.

`tests/test_retr_import.py` adds an invented-record regression: an omitted use is unknown with its price unchanged, while repeated optional elements still fail. It tests a real source-contract distinction without committing the owner-bearing export or depending on a live website.

## Shared publication for monthly imports

`src/import_retr.py` extracts its existing atomic selected-JSON publication into `save_import`. The small-file importer still creates the same snapshot and calls that helper. A monthly importer can now publish its own explicitly scoped source audit through the same immutable directory and checksum pointer, without pretending a locally filtered XML file was the original DOR download. The helper also checks the snapshot identifier before using it in a path.

`requirements.txt` adds pinned `defusedxml` for the forthcoming streaming monthly reader. The actual November XML is 74,647,239 bytes, above the small-report limit. Streaming is needed to keep one return at a time, and the hardened XML parser rejects DTDs, entities and external references without unsafe hand-written declaration scanning. Existing small-file bounds remain unchanged. This adds no account, key or environment setting.

## Streaming the verified statewide monthly file

`src/import_retr_monthly.py` adds a separate command for completed historical XML. `recording_month` requires an explicit completed `YYYYMM` month. `BoundedReader` hashes exact bytes while checking UTF-8 and bounding file/return reads. `read_monthly` uses a hardened streaming parser, validates each return through the existing public-format rules, checks every recording date against that month and rejects duplicate references across the entire file. It retains only whole returns containing a Milwaukee City parcel, preserving other parcels attached to those returns. Counts reconcile statewide, county and selected city scope. Non-city rows are checked before being discarded; omitted city records are never treated as deletions.

`import_monthly` builds the existing selected-data contract with its own historical source URL, exact original-file identity and monthly source audit, then calls shared `save_import`. The original statewide file is not copied; party/mailing/agent/financing fields are not stored. It waits for complete valid XML and unchanged regular-file identity before publishing. An absent city selection is a valid empty local selection, while an empty statewide source is an error. The reader bounds files to 128 MiB, returns to approximately 2 MiB of stream consumption, total rows to 200,000, city rows to 10,000, depth to 64 and total elements to five million. These are explicit project limits, not DOR guarantees. The ordinary 20 MiB importer/watcher is unchanged.

`tests/test_retr_monthly.py` uses invented records to check full parcel/price preservation, exact original hash, scope reconciliation, missing use, wrong-month/truncated-tail failure preservation, duplicates outside city scope, empty selections, unsafe XML/encoding/depth, byte/row/element bounds, changing inputs, partial names and symlinks. All eight new tests passed. A separate real-file run selected all 899 city returns from 16,774 statewide returns into a temporary output, after the optional-use fix. No raw export or invented test row was committed or inserted into the real history by that check.

## Browser-assisted monthly downloading

`src/download_retr_monthly.py` adds an optional visible-browser command. The operator reads and accepts DOR's agreement; the code waits for the historical heading and never clicks Agree. `run_download` opens a fresh isolated installed Chrome/Edge browser, validates one completed month and closes the session afterward. `download_month` checks the public origin, scopes each month link to its unique year group, selects/verifies XML, captures the download and requires the observed source filename. Those year/month controls and actual XML downloading were checked directly through the browser tool.

Completed files are checked with the streaming reader before an immutable raw archive and acquisition audit are kept under ignored `data/raw/retr_monthly/`. Acquisition request/completion times are separate from source dates. The selected import rechecks the archived bytes before publishing; a later publication failure retains the valid archive for recovery. Unexpected filenames, unavailable months, unchecked XML, failed downloads and invalid source data cannot create a new selected pointer. Agreement waiting is five minutes, download-event waiting is thirty seconds and saving is five minutes. The 128 MiB validation limit applies to the completed file; the browser may use temporary disk space during transfer. No URL tokens, cookies, credentials or browser profile are saved. The helper is operator-assisted, not an unattended service or a promise that site controls never change.

`requirements-retr-browser.txt` pins optional Playwright 1.66.1 and includes the regular requirements. The normal app/importer does not require it. It uses an already installed Chrome or Edge, avoiding a separate browser download. `tests/test_retr_download.py` uses fake browser/download objects plus real temporary XML/publication to test completed archives, matching source identity, preservation on malformed data, unexpected filenames, unavailable controls, failure/timeout cancellation and origin/month checks. These tests do not accept terms or replace a real run of this new optional command.

The helper takes one month per run. Each import publishes a checked current selection; the running local intake worker accumulates it into history. Keeping one selection per run avoids a rapid batch replacing intermediate pointers before the worker sees them. Wait for the app to show the new source before importing a different month. This is an explicit current-selection workflow rather than an unverified batch backfill promise.

## Monthly workflow and live reference documentation

`docs/monthly-prices.md` gives Windows setup, direct import and optional installed-browser commands, operator agreement behavior, storage locations, precise bounds and failure/recovery rules. It saves the actual November filename/hash, 16,774 statewide/899 selected city counts, 958 complete nested parcels, 312 explicit zero prices and schema identity. It distinguishes the real browser-tool acquisition, real streaming import and app verification from the optional command's simulated tests and pending live run.

README, `PLAN.md`, `docs/next-session.md`, `docs/local-app.md`, `docs/automatic-prices.md`, `docs/dor-downloads.md` and `docs/sale-price-sources.md` now link that usable monthly route rather than leaving the agreement/source discovery as uncompleted work. `data/README.md` explains ignored raw archives versus selected owner-free data. `docs/release-status.md` records 215 isolated tests, current source inventory and the real app result: 900 groups/observations from three source hashes, zero unresolved groups, 588 positive/312 zero prices and no pending files/errors. These updates preserve the separate limitations of the operator-assisted helper, unattended acquisition and source completeness.

The final local check passed all 215 tests, all 269 documentation links/fences, all 142 source-function/40 method inventory entries, the real source hash/counts and three missing-use flags, and all three frozen report pairs. The browser showed the accumulated data and a multi-parcel whole-price row without captured warnings/errors. Raw downloads and generated data remain ignored; only source, invented tests and explanations are committed.

The final monthly code/guide checkpoint `5f31fb8` also passed both Windows/Linux jobs in [GitHub run 52660413631](https://github.com/henryrio08/the_red_line/actions/runs/52660413631). The release, monthly-use and resume guides now save that observed result while retaining the separate live-command limitation. This final documentation-only record adds no application behavior or new verification claim for the optional browser command.

## Correcting older explanations

README now distinguishes explicit CLI refreshes from the app's optional publisher checks and labels the December 23 annual-sale numbers as a frozen reference rather than permanent current coverage. `docs/learning-guide.md` now describes browser address search through `LocalApp.search`, alongside the existing CLI, and includes the monthly import branch in its current scope. These corrections remove older prototype claims without changing source facts or application behavior. The consolidated project guide is being prepared separately as the main reading path; detailed inventories remain references.

## One connected project breakdown

`docs/project-breakdown.md` is the main guide to the whole project: purpose, one architecture diagram, languages and folders, source modules grouped by feature, data meanings, a search-to-report trace, snapshots/notes/packets, background updates, a change-location table, a safe comparison-rules exercise, concepts and remaining work. Its 3,556 words replace the need to read the chronological log first. The first four sections provide the big picture; the other sections are references for making changes. The detailed function inventory and this file remain available for specific questions.

README and the learning guide now point there first. `docs/product-vision.md` replaces its older baseline paragraph with the current local workflow and separate remaining product work. `docs/next-session.md` no longer says notes are unimplemented, and `docs/comparison-method.md` distinguishes the CLI's 2024 default from the app's initial 2026 selection. The consolidated guide's local links and code fences were checked against the repository, and its mutable live-test details link to release/monthly status rather than repeating a soon-stale result.

## A civic field-guide visual design

`templates/app.html` adds a chapter index, a brief working-method margin note and a keyboard skip link around the existing workspace. Search, transfer watch, reported prices, source coverage and mortgage context have explicit section destinations. All 51 existing IDs, 24 controls, labels and functional attributes remain intact. The new structure gives the long evidence page a readable hierarchy without adding a new data claim or changing browser behavior.

`templates/app.css` replaces repeated rounded panels with ruled paper sections, a serif masthead, red margin thread, compact chapter navigation, square controls and tabular source records. At desktop widths the chapter index stays beside the content; at narrow widths it becomes a compact wrapping index. Table containers retain horizontal scrolling and focus states remain visible. The palette uses local system fonts and CSS only, with no new external assets or dependencies. These changes affect the running app, not previously frozen report/packet HTML.

Browser verification covered a 1280-pixel desktop and a 390-pixel mobile layout. Search returned the expected candidate list; chapter navigation and the multi-parcel document filter worked. At 390 pixels the page remained 390 pixels wide and the 980-pixel price table scrolled within a 354-pixel container. The mobile search form starts about 510 pixels from the top, so the opening view includes the search task. All chapter targets exist; no browser warnings/errors were captured. The temporary viewport override was cleared afterward.

## Live downloader timeout and progress

The first uninterrupted real command run reached the month request after the operator accepted DOR's agreement, but exceeded the original five-minute save limit. It published no selection and left no completed raw archive. Its timeout reached the terminal as an empty message, which made the failure difficult to understand.

`src/download_retr_monthly.py` now allows a ten-minute save, prints request/transfer/validation/import progress, and turns a save timeout into a clear failure stating that no selected data was published. Other empty exception messages fall back to the exception's class name. Operator waiting stays five minutes and the event-start wait stays thirty seconds. `tests/test_retr_download.py` now asserts the useful timeout message along with cancellation, removal of failed staging and preservation of selected data. This adjusts a limit based on an observed real failure; it does not claim a completed live acquisition. A fresh live retry is in progress.

## Successful full command run

The retry completed the actual command in installed Mac Chrome: operator agreement, automatic XML/month choice, completed transfer, whole-file validation, immutable raw archive/acquisition audit, archive recheck and selected publication. No manual file copy or import command was used. The original 74,647,239-byte hash matches the earlier source exactly; the selected data has 899 returns/958 parcels. Existing history stayed at three sources/900 observations with no artificial replay duplicates or unresolved groups, and all three frozen report pairs still verify. Raw originals remain ignored and local.

The monthly-use, source, app, resume, plan, README and release/data guides now record that observed live success, retaining Windows browser, unattended operation and source-coverage limitations. The detailed audit/UTC times are in `docs/monthly-prices.md`; `docs/release-status.md` also saves the visual/learning deliverables and passing Windows/Linux code check. Older checkpoint paragraphs describe their then-current evidence; this section records the completed live run.

Final checks passed all 215 local tests and Windows/Linux CI for `04df254`, all 291 local links across 27 Markdown files, paired code fences and every source-function/method inventory entry. The real archive and selected hashes/counts, replay preservation and three frozen report pairs also verify. Downloaded party-bearing originals and generated app data remain outside commits. The local app is left running for the redesigned preview.


## A clearer report workspace and safer notes switching

`templates/app.html` places the open report immediately after the property search. This keeps the next action close to the parcel choice instead of below the transfer and price tables. Matching parcels live in a native expandable section, so they can be folded after a report opens and reopened when needed. The chapter index gains a shortcut that appears once a report is open. The report heading can receive keyboard focus, and each wide table has a named, focusable scroll region with an arrow-key hint. These small structural changes help people move through a long evidence page with a keyboard or a narrow screen.

The same file adds an inline choice before changing an open report that has selected or pasted notes. “Keep current report” is the first choice. “Switch report and clear notes” states the consequence directly. The explanation tells the user to copy pasted text before switching and distinguishes these temporary inputs from already saved notes files and frozen reports. The choice sits inside the current workspace so the user can still see which report is open.

`templates/app.js` now keeps a requested replacement in `pendingReport` until the user chooses. `displayReport` returns `false` when that choice is needed, leaving the current heading, links, notes and prepared results intact. `resolveReportSwitch` either cancels the replacement or opens it and clears the previous report's temporary inputs. Reopening the same frozen report preserves its notes and result links. Opening a report focuses its heading and folds the parcel choices. A map rebuild or new report can already have been saved before this display choice appears; canceling keeps the current workspace and does not delete the newly saved version.

The search listener clears old parcel choices before requesting another search, then labels returned choices with the submitted address text. A failed second search therefore cannot leave an older list looking like the new result. Build and reopen buttons receive specific accessible names containing their parcel/report context. `work` also disables the notes textarea during an action, keeping the text being submitted consistent with the visible input. The new `updateChapter` helper marks the visible chapter with `aria-current="location"` while scrolling, without moving keyboard focus. These interface changes leave the source definitions and frozen evidence builders in place.

`templates/app.css` keeps the paper, serif headings and red margin thread, with larger secondary text and source-table type. Buttons, form fields, expandable headings and chapter links have at least 44-pixel targets. The chapter indicator and notes-switch choice use the existing palette; narrow screens use two columns of chapter links and stacked workflow actions. Table scroll areas retain their own horizontal scrolling and visible focus outlines. This makes the existing field-guide design easier to read and operate without adding fonts, images or a framework.

`tests/check_app_workflow.cjs` uses invented reports and a small fake page to test draft/file preservation, canceling, confirming, reopening the same report, stale confirmations, safe address text, focused headings, folded results and chapter indication. It does not open a service or touch real notes. `tests/test_local_app.py` adds one optional Node-backed method that runs this harness alongside the existing application tests. The complete local suite passed 216 tests; actual layout and browser interaction are checked separately.


## Saving the polish checks and run instructions

`docs/local-app.md` now explains folded parcel results, the current-report shortcut, keyboard table scrolling and the keep-or-clear choice before changing report context. Its test count is current. `docs/next-session.md` puts this design checkpoint near the startup command, and `docs/release-status.md` saves the observed desktop/mobile and notes-preservation results without implying Windows browser or native-picker proof. `docs/learning-guide.md` corrects the current test/method totals while retaining explicitly labeled older checkpoints. These explanations help a new reader reproduce the current interface rather than following its older behavior.

The browser checks confirmed a 390-pixel page with a contained 980-pixel table, working keyboard horizontal scroll, at least 44-pixel chapter targets, and no overflow at 320 pixels. Search returned 548 matches for `W VILLA`; reopening a report folded that list and focused the report heading. An invented pasted draft survived canceling and same-report reopening, then cleared only after the explicit switch choice. It was never exported as a packet. No browser warnings/errors were captured, and the viewport override was reset.

Final documentation checks resolved 292 local links across 27 Markdown files, paired code fences and all 142 source-function/40 method/18 app-helper inventory entries. All 54 pre-polish app IDs remain present. The three existing frozen report pairs verify, and accumulated history remains at three sources/900 groups/900 observations with no unresolved groups.

The design/workflow checkpoint `8e37560` also passed both Windows and Linux jobs in [GitHub run 52836240151](https://github.com/henryrio08/the_red_line/actions/runs/52836240151). The release table now records that current result. This final documentation-only update saves the observed check without changing application behavior.


## Property reports and packets in the field-guide design

`templates/property_report.html` carries the workspace's paper palette, serif headings, ruled sections and red margin into newly built property reports. A section index and skip link give the long document clear destinations. Property highlights have explicit recorded labels, physical comparison tables sit above deeper review details, and source dates and snapshot identifiers can wrap. Named table regions can receive keyboard focus for horizontal scrolling. The responsive rules stack the index and comparisons on a narrow screen; the print rules use the full page, repeat table headings and allow long evidence sections to continue across pages. The report remains one self-contained HTML file.

`src/report_sections.py` adds `render_disclosure`, a small shared presentation helper. Its callers build and escape one body of evidence, then pass that owned markup to the helper. It puts the same body in a collapsible screen section and an ordinary print section. The template shows the relevant version for each medium. This avoids relying on a browser to print a closed disclosure, and it does not need JavaScript or change which sections the reader has opened. Only the title and CSS class are escaped here; the body must already come from the project's escaped renderers, never directly from a source row or supplied notes.

`src/comparison_view.py` uses that helper for repeat-sale details and the complete selection-rule/accounting explanation. Each comparison now presents price/date, parcel identity and physical differences before location and condition review. Its physical table and source-row accounting table have names and keyboard focus targets. The candidate selection, signed differences, recorded prices and physical ranks still come from the existing comparison result; this renderer organizes their presentation.

`src/review_view.py` uses the same disclosure helper for geometry sources and sale/current record checks. The short distance, disagreement count and unresolved condition labels remain visible beside each comparison. The full check table is a named keyboard scroll region, and the print presentation receives the same escaped dates, raw fields, source versions and cautions as the screen disclosure. This keeps supporting evidence available when a reader prints a report without opening every section first.

`src/packet_view.py` replaces the long semicolon-separated comparison facts with six labeled entries: building area, construction year, bedrooms, full baths, half baths and lot area. Each entry pairs its recorded value with its signed difference from the subject. Price/date and parcel/assessment-year context have their own lines, and each comparison article is named by its original physical rank. This makes the summary easier to scan while preserving the same source values and explicit unknown condition.

`templates/evidence_packet.html` gives the portable summary the matching masthead, dated cover context, six section shortcuts and skip link. Supporting-file links remain separate and usable after ZIP extraction. The source-date table has a scrolling hint and named keyboard region. Print styles retain the static evidence, notes, questions, citations and supporting filenames, with wrapping for long dates/references and room for long sections to span pages. All existing template placeholders remain in use; there are no external fonts, scripts or new dependencies.

These presentation changes apply when a report or packet is generated again. Previously frozen reports and exported packets keep their original bytes. Exporting a new packet still copies its selected original report/audit exactly, including an older report's design; it does not silently restyle that supporting record. The packing, source selection, note validation and manifest checks continue through their existing builders.

`tests/test_property_lookup.py` adds a small test-only HTML parser for checking unique IDs, resolved section links and named keyboard table regions on generated reports. `tests/test_review_view.py` compares each screen/print detail body and confirms rendering does not change its input evidence. `tests/test_packet_export.py` checks the six labeled fact/difference pairs, explicit subset ranks, packet navigation and unchanged rendering inputs. These checks protect document relationships and evidence preservation; they do not assert decorative CSS declarations. The complete local suite passes 218 tests.


## Saving the report and packet verification

`docs/evidence-packet.md` now explains the chapter index, signed fact/difference pairs, complete print details and how to obtain the new design by generating a new report. `docs/local-app.md` repeats that frozen-file distinction beside the workflow. `docs/next-session.md` adds a short resume checkpoint, and `docs/release-status.md` saves the observed browser, exact-copy and regression results. The local suite is current at 218 tests; native PDF page-break review is kept separate from generated-markup and screen-layout checks.

The real six-comparison report and full/rank-three subset packets generated successfully. Their ZIP contents and manifests match every file, and copied source report/audit bytes remain exact. Three earlier frozen report pairs retain their hashes. Browser checks covered section focus, readable comparison details, relative supporting-file links, explicit five-parcel omissions and contained mobile layouts; no warnings/errors were captured. The final report preserves the first preview's underlying facts, source versions, comparison ranks, history and review data. Print details use the same escaped body as the screen disclosure, with no display-state script or new evidence calculation.

The final report/packet checkpoint `b3b1e2f` passed both Windows/Linux jobs in [GitHub run 52839119579](https://github.com/henryrio08/the_red_line/actions/runs/52839119579). All 295 local documentation links across 27 Markdown files resolve, fences pair, and every source function/method appears in the learning inventory. The release table now records this current result; this final change only saves the observed check.


## A clearer notes-writing workspace

`templates/notes_editor.html` brings the editor into the same field-guide design as the reports and packets. The section index and keyboard skip link lead directly to writing, while an introduction shortcut keeps importing easy to find after the writing/save areas. Subject, selected year, comparison count and frozen reference links retain their fixed context. The keeping-work area separates a portable JSON copy from an optional browser draft, so the two save choices have distinct purposes. The replacement panel puts `Keep editing` before `Replace form`. Responsive styles group observation metadata, give long text its own space and keep navigation/controls large enough to operate on a narrow screen. All existing control IDs, labels and template placeholders remain in use; the generated editor stays self-contained.

`templates/notes_editor.js` adds `NotesEditor.updateCount` and extends `field` with associated hints and character counts. Counts use the same trimming characters and Unicode code-point lengths as the existing validator. An emoji therefore does not count as two JavaScript string units. Excess text is flagged with a visible count and `aria-invalid`, while the full entered text remains available for correction or an unfinished draft. Input listeners update the count without rerendering the active field, keeping its cursor and selection stable. This is guidance around the existing limits, not a second notes schema or a silent text filter.

The same script groups parcel, date and time context before the longer reference/statement fields and adds optional empty-state explanations. Zero observations or questions remain valid; a row that the user adds must still satisfy its existing required-field rules before download. The status copy now distinguishes starting notes, an imported copy, a saved browser draft and unconfirmed changes. After the user keeps the current form or accepts a replacement, focus returns to the purpose field rather than staying on a newly hidden choice button. The change leaves import tickets, replacement decisions, draft storage rules and exact JSON download behavior in place.

`tests/check_notes_layout.cjs` supplies a separate invented DOM for the actual editor constructor and renderer, rather than weakening the existing controller/transfer doubles. Its optional method in `tests/test_notes_validation.py` checks counts and full-text preservation, associated guidance, optional empty states, row renumbering and keyboard focus. The existing validation, async transfer, storage-failure and packet-byte tests continue to cover the underlying notes contract. These isolated checks are distinct from the real-browser layout and transfer checks.

The new layout and script apply when an editor is generated again. Older editor HTML keeps its embedded version, and the adjacent original report/audit remain unchanged. The learning inventory now includes eighteen notes-editor methods alongside the unchanged seven notes helpers, eighteen app helpers, 143 Python functions and 40 Python methods.

All 219 local tests pass, including the new rendered-editor check. That check caught a counter lookup while a newly built row was still detached from the page. Observation and question containers are now attached before their counters initialize; adding a row works through the real renderer as well as the browser.


## Reaching the form and saving the editor checks

`templates/notes_editor.html` adds prominent writing/import shortcuts immediately after the introduction. The phone's full context and source links can still be read, while `Start writing notes` reaches the form in one action. `docs/notes-editor.md` explains the counts, guidance and saving choices, and corrects the older test totals/report-switch wording. `docs/local-app.md` and `docs/next-session.md` explain that a fresh editor is needed for the new embedded version. `docs/release-status.md` saves the observed browser results, source-copy preservation and limits of the stalled download check.

Browser checks used an isolated invented report, including complete notes, draft save/restore, keep/replace/reject paste behavior, field focus and 390/320-pixel layouts. The writing shortcut appears about 400 pixels down on a phone. A download request was observed, but its event wait stalled and no matching new file was verified in Downloads; this is not a new completed-save claim. A clean real-subject preview contains no invented observations/questions, copies its original references exactly and leaves all five checked report pairs available. The existing race, failure and exact-download tests still pass with the new presentation.

The final editor checkpoint `e4a9cad` passed both Windows/Linux jobs in [GitHub run 52842831424](https://github.com/henryrio08/the_red_line/actions/runs/52842831424). Documentation checks resolved all 298 local links across 27 Markdown files and the complete source/browser inventory. The original 28 editor IDs and placeholders are preserved, all five frozen report pairs verify, and price history remains unchanged. This final documentation-only update saves those observed results.


## Lending map field-guide polish

`templates/map_panel.html` replaces the fixed narrow sidebar with a brief county overview, a map/legend layout and a full-width tract table. On phones the map comes before the longer legend, coverage and methods. Skip/jump links, larger controls and a named keyboard scroll region make the same evidence easier to reach. Purple remains the quantitative rate scale; the crimson branding does not represent historical grades. Explicit display-status labels keep low counts, absent decisions and measured zero rates distinct.

`templates/lending_map.js` adds two small helpers. `filterTracts` filters existing row text and announces match/no-match counts without changing the source data. `initializeLendingMap` enables filtering independently of Leaflet, moves the existing Folium map into the page slot after initialization, invalidates its dimensions and restores the same county bounds. The reset control restores those bounds. Failed external libraries leave a readable table and explanation.

`src/build_map.py` embeds the helper script and original computed bounds, adds row headings/display statuses and disables wheel zoom so scrolling the document is easier. The street provider returned blocked tile images during the live check; the new view uses the checked Census polygons without a street basemap. It keeps the cohort, bins, suppression and input checks intact. Existing output files are not rewritten by editing source; build a new report to use the new layout.

`tests/check_lending_map.cjs` checks filtering, no-match/reset behavior, unchanged row text, missing-library fallback, mounting and county reset with invented objects. `tests/test_map.py` runs it optionally with Node and checks inclusive color-bin boundaries. All 220 local tests pass. Real generation retained 7,783 county decisions, 712 denials, a 9.15% county rate and 302 tract boundaries: 174 displayed, 121 low count and seven without eligible decisions. Browser checks verified search/no-match/reset, map loading, 302 rendered tract paths and a contained 390-pixel layout. Map geometry and public counts remain embedded; Leaflet libraries still require internet access.

Final map documentation checks resolved 299 local links across 27 Markdown files and verified source inventories/fences. The old and new map metadata identify the same joined input hash. `docs/methods.md` now explains the current map presentation and its external-library requirement separately from later research.

The lending-map checkpoint `91d72fc` passed both Windows/Linux jobs in [GitHub run 52897104263](https://github.com/henryrio08/the_red_line/actions/runs/52897104263). README, the resume guide and learning guide now say internet access loads map libraries, without claiming street tiles are part of the new view. This final documentation update saves the observed CI result and keeps startup descriptions consistent.


## Property-map service groundwork

`src/property_map.py` validates finite Milwaukee-area view envelopes, requires a city source count before fetching at most 500 shapes, rejects incomplete/duplicate responses and projects geometry to parcel identifiers and source geometry dates only. Wide/dense views ask the user to zoom instead of silently truncating. Context layers come only from checked local historical/lending files; analytical low-count lending rates are omitted.

`src/local_app.py` connects bounded browsing, prepared layers, exact property selection and frozen report data to the existing service. Selecting a property reuses the checked MPROP record and exact parcel-cache workflow; an unavailable geometry source stays labeled. `src/serve.py` adds explicit map routes and owned static assets. Generated HTML can be embedded by the same local origin, while other responses retain frame denial; original report/export validation remains unchanged.

`templates/vendor/` keeps the already-used Leaflet 1.9.4 JavaScript, CSS and BSD license locally. The assets came from the same pinned npm distribution used by the prior map, with verified HTTPS via the project's certificate bundle. No map tile provider, account or key is introduced.

`tests/test_property_map.py` uses invented shapes to check coordinate bounds, dense-view limits, complete response checks, duplicate rejection, owner-field projection, unchanged inputs and missing context states. A separate live test loaded eight shapes in a small Milwaukee window. This is browsing geometry, not a claim of complete current sales or a replacement for frozen report sources.


## Making the map the main workspace

`templates/app.html` puts the interactive parcel map first and keeps a separately scrolling property/evidence panel next to it. Address search remains the keyboard-friendly route to exact parcel selection. The panel preserves the earlier report, context preparation, notes, packet, saved-library and source/update controls. Notes and printable summaries now also open in named same-origin frames alongside the map, with their standalone links retained. On phones the map comes first and the panel follows vertically.

`templates/app.css` gives the workspace the existing paper, ink and crimson field-guide identity. Desktop map and evidence columns fill the window independently; narrow layouts stack without squeezing the writing tools. It adds readable property facts, historical cards, comparison summaries and larger map controls.

`templates/property_map.js` owns browsing geometry and optional context layers. Parcel outlines can be selected by click or keyboard. Exact selection reads checked city facts and sourced historical cards. Opening a saved report shows its frozen facts and comparisons; locating a comparison changes only the map highlight. Request counters prevent older browsing/report responses from replacing newer choices. Historical grades and lending outcomes use distinct scales; low-count lending rates remain undisplayed. No street basemap is requested.

`templates/app.js` connects search results and map clicks to that same selection path. Evidence is built only after exact selection. An open notes editor, selected notes file or pasted notes activates the existing keep/switch choice before changing reports/properties. Cancelling preserves the current workspace. Confirming closes the editor only after the next property loads successfully. Saved files and frozen reports remain intact.

The live city test found that ArcGIS can return envelope candidates outside the exact requested geographic window. `src/property_map.py` now validates and reconciles the entire response before filtering exact intersections locally, retaining source/visible/outside counts. This is explicit spatial filtering rather than an incomplete download. The initial real view returned 93 candidates, including 18 outside the exact window.

`tests/test_property_map.py` checks that reconciliation and duplicate rejection even for outside candidates. `tests/test_local_app.py` checks owner-free geometry projection, failed-location facts and frozen report preservation. `tests/test_serve.py` covers map routes, ambiguous query rejection and same-origin frame headers. `tests/check_app_workflow.cjs` adds open-editor preservation/clearing checks. The CI workflow checks the new browser script's syntax. All 229 local tests pass at this checkpoint; complete live interaction and responsive checks are still in progress.


## Keeping map exploration and notes predictable

`templates/app.html` folds longer history behind a labeled disclosure and adds direct evidence shortcuts. It explicitly explains that editor notes need a downloaded/selected or pasted JSON copy before packet inclusion. `templates/app.js` preserves an already open editor when Prepare is clicked again. `templates/property_map.js` adds a scale, a return-to-subject control, readable area numbers, correct numeric zeros and a separate comparison request counter. A missing geometry clears the old highlight rather than labeling another home's shape. Browsing layers never change a frozen report's values.

`tests/check_property_map.cjs` runs the real browser class with invented DOM/layer objects and deliberately reversed response completion. It checks newest-view/subject/comparison guards, safe citation protocols, numeric zero preservation and absent-area labels. `tests/test_property_map.py` runs that driver when Node is available; the full local suite now passes 230 tests across 32 modules. `templates/vendor/README.md` records the local Leaflet asset origin and unchanged license. README, product vision, app/resume guides, complete project breakdown and learning inventory now explain the map-first journey and its limits.

Live browser checks verified 75 exact intersecting outlines from the initial 93-candidate city response, a map-click selection of 4212 W HIGHLAND BL, keyboard selection, a 2024 report for 10376 W VILLA AV with six displayed comparisons from 759 eligible parcels, a purple comparison location, embedded editor/packet summary, cancel-preserved notes and a confirmed successful switch to 2040 W BOLIVAR AV. The historical/lending legends rendered together with their distinct scope/suppression labels. A 390-pixel layout had exactly 390 pixels of document width and a contained 354-pixel map. The first map checkpoint `dcdb79a` passed both Windows/Linux jobs in [GitHub run 52918876507](https://github.com/henryrio08/the_red_line/actions/runs/52918876507).


## Final preservation and narrow-layout checks

`tests/check_app_workflow.cjs` now exercises the real exact-property selection helper: a pending selection preserves the current report, cancellation keeps notes, a confirmed failed request keeps the editor/pasted text, and a successful confirmed request clears those temporary inputs. `templates/app.js` exports that helper for this isolated check without running browser startup. `src/property_map.py` also rejects malformed feature properties with a readable source error instead of dropping the connection.

The final live narrow check kept a 320-pixel document, 284-pixel editor frame and 282-pixel embedded content without horizontal overflow. The writing shortcut reached the form. Repeated Prepare kept the same editor, and returning to the selected property restored its red outline. All 230 local tests still pass. All six frozen report pairs verify, the three original saved hashes match, and real imported price history remains three sources/900 groups/900 observations/zero unresolved. The learning inventory includes all 146 Python functions/44 methods and the current browser members. Release status saves the evidence and remaining scope.


The final map-code checkpoint `1f841a1` passed all 230 tests on both Windows and Linux in [GitHub run 52920116661](https://github.com/henryrio08/the_red_line/actions/runs/52920116661). Current guide dates now reflect this checkpoint. Documentation checks resolved every tested local link and code fence across the tracked/new Markdown files, and the full Python function/method inventory matched the source. The local preview is running with the same opt-in publisher checks and Downloads intake settings; all generated data/evidence remains ignored by Git.


## Recovering from a slow public parcel service

The final live API check loaded 114 checked archival areas and 302 checked lending tracts, verified that analytical rates were omitted, and confirmed local assets and frame headers. Two subsequent public parcel requests timed out. This is an observed availability limit rather than a completed live-request claim. Earlier successful 93-candidate/75-intersection and exact-selection checks remain valid.

`templates/property_map.js` now preserves already loaded outlines at their actual coordinates if a later request fails, labels the new view potentially incomplete and reveals a retry control. `templates/app.html` and `templates/app.css` place that control beside the map status, so retrying does not reload or discard an open report/editor. `tests/check_property_map.cjs` verifies failure retention, visible retry state and the incomplete-view message. Address search, checked facts and cached exact geometry remain separate from the public browsing request. The source timeout still needs a successful later request; the app does not claim current full coverage during an outage.

The next fresh browser request returned an empty intersection result, so a live timeout-button check did not complete. `src/property_map.py` now explicitly distinguishes no returned shapes from no properties existing, with an invented empty-response check in `tests/test_property_map.py`. Retry/retention behavior remains covered by the simulated driver; the public source's changing availability/results are recorded as a limit.

The final recovery checkpoint `97ed911` also passed both Windows/Linux jobs in [GitHub run 52920843975](https://github.com/henryrio08/the_red_line/actions/runs/52920843975). The final documentation pass checked 27 Markdown files, 291 local links, fences and the complete source inventory. This documentation-only checkpoint records those observed results.


## Saving checked outlines and moving city requests into the background

`src/parcel_cache.py` is the map's browsing-only reliability layer. It rechecks cached source identity, checksum, date, count reconciliation, allowed fields and polygon intersections before reuse. A view is recent for 15 minutes and usable as labeled saved context for at most seven days. At most twelve complete nonempty views are retained (four MiB per view); atomic replacement and a separate ignored directory keep report evidence untouched. Empty, malformed and failed responses do not overwrite an earlier checked nonempty view. A disk failure still permits session-only checked outlines.

The same file starts at most one city worker and queues no obsolete views. Repeated/parallel clients share that active request; the latest browser can poll for its own view after it finishes. Browsing-only HTTPS reads use certificate verification, a six-second socket timeout and a four-MiB response limit. Failures trigger a shared 30/60/120-second cooldown. These are socket limits, not a guarantee that an entire two-request transfer finishes in six seconds. No new provider, dependency, account or key is introduced.

`src/local_app.py` owns one cache under `reports/app/parcel_views` and returns immediate progress or saved results through `map_view`. `src/serve.py` accepts an explicit `refresh=1` on that one bounded view route, rejects duplicate/blank/unexpected parameters and preserves the frozen-report route contract. `tests/test_parcel_cache.py` uses invented geometry, a controlled clock/worker, simultaneous clients and temporary folders to check persistence, corrupt/expired caches, source failures, cooldowns, empty-result preservation, write failure, pruning and request bounds. `tests/test_serve.py` checks the explicit refresh route. The next browser change will consume this progress contract without holding a request open while the city responds.


## Cancelling old views and showing background progress

`templates/property_map.js` adds `requestParcelView`, a cancellable request used only for browsing. `cancelView` stops old browser requests and progress timers as soon as map movement begins. `loadView` validates the current zoom/extent; `readView` shows any saved geometry immediately and polls background work at bounded intervals. Only an explicit first retry sends `refresh=1`; subsequent progress reads cannot restart a completed source check. Polling stops after twenty waits, and a local request has an eight-second browser deadline. Neither operation replaces the selected property, report, notes or packet.

The script keeps old outlines when the city returns no shapes and preserves the server's saved date/cooldown message. `templates/app.html` and `templates/app.css` give the map a stable canvas, a focusable scrollable progress message and an overlay retry button. Progress text or retry visibility therefore cannot continually resize the viewport and trigger more map requests. `tests/check_property_map.cjs` now checks cancellation, progress completion, first-only forced refresh, empty/failure retention, request deadlines and a bounded polling stop using invented responses and a fake clock rather than waiting in real time.


`src/parcel_cache.py` now makes room before writing a new cache file: a locked old file cannot cause unbounded disk growth. Its reader also rejects unexpected collection/feature/geometry fields. `tests/test_parcel_cache.py` checks the locked-file case and these malformed inputs. The full local suite passes 244 tests across 33 modules at this checkpoint.

`tests/preview_parcel_cache.py` is a separate manual browser fixture, labeled TEST ONLY. It serves invented report/parcel data from a temporary folder on port 8769 and uses a small state file to simulate delay, timeout, empty results and clock aging. It makes no city requests and touches no real evidence. The same real app, cache, editor and HTTP code run behind that fixture. It is intended to verify visible recovery and notes preservation in addition to isolated tests; close the test server when finished.


## Saving the observed reliability checks

The isolated browser retained one saved outline and an unsaved invented purpose through timeout, cooldown, successful recovery and empty results. The editor URL stayed unchanged, and the map stayed 778 × 324 pixels as progress/retry changed. Both 390/320-pixel document widths remained contained. The script now explicitly dates retained outlines when the current window has no saved result, so visible older geometry cannot be mistaken for a newly complete view. The preview state reader accepts a UTF-8 BOM for Windows PowerShell.

A real city check returned progress in 0.0053 seconds and eight validated outlines on the next poll. Restarting the real server retained that exact checked timestamp and loaded the same eight outlines in 0.012 seconds. These timings describe this run only. The city remains a dependency for unvisited/expired views. `request_parcel_json` now converts an incomplete HTTP transfer into a recoverable source failure; its test covers a truncated response as well as size/socket limits.

`docs/parcel-map-reliability.md` collects user-visible behavior, limits, implementation flow and a Windows TEST ONLY preview procedure. README, app/resume guides, release status, the complete breakdown and function inventory explain the new layer without calling it report evidence. The code checkpoint `85032e3` passed all 244 tests on both Windows/Linux in [GitHub run 52922828522](https://github.com/henryrio08/the_red_line/actions/runs/52922828522).

The isolated preview also disables publisher/context acquisition controls and prepared real context layers. Its invented browsing source and temporary evidence stay separate even if those controls are clicked during a manual check.


## Distinguishing a forced refresh from a recent cache hit

A review found that an explicit refresh of a still-recent saved view could return old data as ready on its next poll, hiding the pending/failed check. `src/parcel_cache.py` now tracks the failed view key and excludes an active/failed same-view check from that shortcut. Other recent views can still load immediately. `tests/test_parcel_cache.py` checks progress, failure/cooldown and recovery for this exact case. The full suite now passes 245 local tests across 33 modules; the previously observed Windows/Linux checkpoint had 244 before this additional case.


The final code `f7111d5` passed all 245 tests on both Windows and Linux in [GitHub run 52924031551](https://github.com/henryrio08/the_red_line/actions/runs/52924031551). The final real browser showed 57 checked initial-window outlines and 79 around the reopened 2024 subject, with the same six frozen comparisons. All six report pairs and the three original saved hashes verify; real price history remains unchanged. Documentation checks resolved 298 local links across 28 Markdown files and the complete 151-function/50-method Python inventory. This documentation-only commit records those results and closes the isolated preview while leaving the real app available.


## Reusing a checked area while panning and zooming

`src/parcel_cache.py` adds a 20% cushion on each side of a requested viewport, within the existing city/size limits. If the expanded query is too dense, the worker retries the exact viewport; it never silently truncates shapes or requires extra zoom solely because of the cushion. Cached entries keep their actual checked bounds and native source counts. The API declares those bounds separately from screen coordinates and adds a content version for geometry, independent of the check time.

`contains_bounds` and `_covering` reuse one fully checked enclosing window, including after restart. A partial overlap or a union of neighboring files cannot masquerade as a checked window. Existing cache files still validate under the same source/date/field/checksum contract. `tests/test_parcel_cache.py` checks neighboring pans, zoom-ins, restart reuse, partial/adjacent windows, region limits, dense-buffer fallback and content-version changes without altering report evidence.


## Keeping parcel paths in place

`templates/property_map.js` now keeps one entry per city object identifier. `bindParcel` attaches the existing click, tooltip and keyboard behavior to newly created paths; `renderParcels` adds, removes or replaces only changed features. An unchanged content version skips all path updates, and metadata-only changes retain the same path. `clearParcels` resets geometry plus its reuse metadata together. `containsMapView` and `canReuseView` avoid HTTP entirely for a recently checked enclosing area; old, partial or invalid coverage still goes through the checked server flow.

Map movement now settles for 180 ms rather than 700 ms before a needed read. A ResizeObserver updates Leaflet's dimensions when the actual canvas changes, while the progress area remains stable. The compact toolbar offers an explicit Check outlines action so a user can request a source check even within a recent cached area. `tests/check_parcel_render.cjs` exercises the real reconciliation methods with invented layers: unchanged path identity, changed/removed features, updated keyboard selection, local covered-view reuse, expiry and clearing. The existing transport driver continues checking cancellation and recovery separately. Backend tests additionally cover newer enclosing data and forced refreshes within a covering window.


The enclosing-window lookup prefers the most recently checked candidate before using area as a tie-break. This avoids an older exact-window cache entry hiding the completion of a new buffered refresh. Its regression test keeps both formats on disk and verifies that the new check time/bounds win. The isolated preview now records its invented source calls in a separate temporary JSONL log so browser pan/zoom checks can verify actual request reduction without injecting code into the page.


## Recording the smoother-movement checks

The isolated browser's source log stayed at two calls after a pan, zoom-in and zoom-out inside prepared coverage. Moving beyond coverage added one source check; choosing Check outlines added one more, for six calls total. The same editor URL and unsaved invented purpose remained intact. At 390/320 pixels the toolbar stayed 44 pixels tall and no document overflow appeared. A real check returned 20 surrounding-area outlines; a nearby request reused their timestamp/content version in 0.004 seconds. These are observed checks, not an FPS or uptime guarantee.

The renderer fingerprint now compares explicit geometry type/coordinates and taxkey, so JSON object field order cannot cause false replacements. Its focused driver also renders 500 invented features, changes one, and verifies one addition/removal with other layer identities retained. README, app/resume guides, the complete breakdown, reliability guide and function inventory now explain checked-area counts, the cushion/density fallback and the new rendering behavior. The `f051e13` checkpoint passed all 255 tests on Windows/Linux in [GitHub run 53035865725](https://github.com/henryrio08/the_red_line/actions/runs/53035865725).


The final pan/zoom checkpoint `c04b494` passed all 255 tests on Windows and Linux in [GitHub run 53036911245](https://github.com/henryrio08/the_red_line/actions/runs/53036911245). The real browser loaded 210 outlines in its initial prepared area and 120 around the reopened frozen 2024 report, then reused the latter during zooming. Those counts describe different surrounding envelopes, not changed comparison cohorts. All six report pairs and three original saved hashes verify; imported price history remains three sources/900 groups/900 observations/zero unresolved. Documentation checks covered 28 Markdown files, 301 local links and all 153 Python functions/51 methods. The isolated fixture was closed; the real preview remains available.


## Finding homes by address and parcel identifier

`src/property_finder.py` adds conservative matching for common direction/street words and a bounded owner-free label reader. Original recorded addresses remain the displayed labels. Search can skip direction/suffix words and use ordered word prefixes; the old substring path remains available. Exact ten-digit or 3-4-3 parcel identifiers preserve leading zeroes. Results keep ambiguity and the full match count instead of automatically choosing a home.

The same file's `PropertyLabelCache` retains at most 2,000 selected labels from one verified snapshot. Missing and duplicate records remain explicit; duplicate rows never donate an arbitrary address. A changed source hash invalidates cached labels, and a failed mid-read check leaves the previous cache intact. Only taxkey, address, assessment year and record-state/count fields are returned. `src/property_lookup.py` uses the matcher for browser/CLI search without changing report calculations.

`src/local_app.py` connects one label cache to the checked MPROP snapshot, with its source/retrieval dates. `src/serve.py` adds a bounded read-only label route; duplicate/unexpected query fields are rejected. `tests/test_property_finder.py` checks matching, exact IDs, ambiguity, field projection, source changes and bounded storage. Service/route tests check provenance and invalid-request preservation. These labels are browsing aids and never rewrite frozen evidence.


## Browsing nearby addresses without changing evidence

`templates/property_picker.js` owns the new nearby-parcel browser and loaded-outline preview. It groups repeated outlines by taxkey, filters the nearby bounding-box candidates, pages eight rows at a time, and labels them from a separate checked city-record request. Counts describe loaded browsing candidates, not a measured neighborhood/property inventory. Missing/duplicate records remain labeled and cannot be selected as a unique current record. Failed or delayed label reads retain earlier labels with their source note; request counters reject older replies.

Locate uses only geometry already loaded in the map. Its dashed amber outline and preview card do not alter the active report or notes. Select calls the same guarded `openMapProperty` path used by search and map clicks. Tooltip/focus labels use recorded addresses when available, and hover/focus highlights make the target visible. Red selected and purple comparison overlays no longer intercept clicks intended for the underlying parcel. The preview is a card beside the map on desktop and below it inside the phone map section.

`templates/property_map.js` connects the picker to reused geometry without rebuilding all paths or repainting every label on each new path. `templates/app.html` adds nearby filtering/paging, a labeled preview and address/ID search guidance. `templates/app.css` retains the field-guide design, provides distinct preview/selected states, and keeps retry controls reachable with a preview open. `templates/app.js` restores the picker's disabled pagination/selection states after other workspace operations. The explicit static route and CI syntax check include the new script.

`tests/check_property_picker.cjs` uses invented DOM/layers to check pagination, filtering, plain-text labels, missing/ambiguous states, preview-versus-selection, focus return, hover, delayed source replacement and failure retention. The existing report/property-switch checks still protect unsaved work. This component performs no external address geocoding and writes no report or notes file.


## Keeping address previews usable during failed updates

`templates/property_picker.js` now validates the complete label batch before changing the browser cache or source identity. Missing, duplicate, unsolicited or unexpected-field records reject the whole update and retain the previous checked labels. A failed request retains their actual source/retrieval dates, and an eight-second browser deadline has a plain-language message. This prevents an incomplete newer reply from erasing useful labels or claiming a new source for old records.

Closing a preview returns keyboard focus to its original control when that control still exists; otherwise it returns to the nearby-list heading without opening the phone keyboard. `templates/app.css` gives list actions 44-pixel targets and the local filter its full available width. `templates/app.js` uses singular search counts and suggests a shorter address or all ten parcel digits for no matches. `tests/check_property_picker.cjs` exercises malformed-source preservation, source dates after failure and the focus fallback. All 266 local tests pass across 34 modules.

The final control review found that finishing an unrelated workspace request could re-enable a list action that had been disabled for a missing/duplicate record. The picker now tracks its current page's Select controls and reapplies their record constraints when the workspace finishes. Its click handler checks the constraint again. The regression deliberately re-enables an invented ambiguous row, then verifies restoration and rejected selection. Preview counts now say one outline or multiple outlines naturally.


## Explaining the property finder and recording its checks

`docs/property-finder.md` is the usage guide for search, nearby filtering, Locate versus Select, keyboard/phone behavior, source dates and incomplete loaded coverage. `docs/learning-guide.md` inventories all 157 Python functions/54 methods and the picker's three helpers/thirteen methods, with examples of token matching, iterators, staged caches, request cancellation and protected selection. `docs/project-breakdown.md` connects discovery to the larger evidence workflow. README, local-app and resume guides now point to these controls, and current test counts replace stale current-summary figures. `docs/release-status.md` saves observed browser/CI checks and source limits.

Real search resolved the written/shortened/grouped-ID example to the same parcel. All 120 loaded real outlines gained address labels; previewing the neighboring home kept the frozen subject report open. Isolated desktop/390/320-pixel checks covered paging/filtering, keyboard selection, shared-address ambiguity and notes-preserving preview/cancel/confirmed switching. All six frozen report pairs, three original hashes and the three-source/900-observation state history remain intact. The TEST ONLY tab/server were closed, leaving the real app available.


The final property-finder code `0a22ec2` passed all 266 tests and browser-script checks on both Windows and Linux in [GitHub run 53046290681](https://github.com/henryrio08/the_red_line/actions/runs/53046290681). Documentation checks resolved 314 local links across 29 Markdown files, paired code fences and the complete 157-function/54-method Python inventory. Subsequent changes save these explanations and observed results.


## Keeping the selected home recognizable while browsing

`templates/property_map.js` now keeps the selected geometry, its white halo and one permanent address label together through `setSelectedGeometry`. The label is placed at the selected geometry's bounding-box center as a browsing aid; it is not a surveyed entrance or independently geocoded home position. It uses the selected checked/frozen address, rather than replacing that identity with a newer nearby label. Empty/missing geometry removes the label and halo while retaining property facts. Late report-location responses still cannot replace the newest selection.

`updateSelection` keeps the map's return control labeled with the selected address and distinguishes a label in view, off screen, still locating, or unavailable. `locateSelected` removes an amber preview and returns to the red subject without changing evidence/notes. The halo remains passive, and report/selected overlays retain click-through behavior. `templates/app.html` adds the address/control state and a four-part outline key; `templates/app.css` gives the subject label, halo key and compact control the field-guide appearance without adding a new toolbar row.

`tests/check_map_selection.cjs` exercises the real presentation methods with invented layers: one plain-text label for multiple shapes, matching halo geometry, in/out-of-view state, recentering without evidence changes, empty/missing shapes, failed lookup and stale response protection. `tests/test_property_map.py` runs it when Node is available; the older transport driver delegates selection presentation to this focused check.


## Connecting nearby rows to their map outlines

`templates/property_picker.js` keeps a selected-home summary above the nearby filter, using the active checked/frozen address. It explains whether the selected row is on another page, hidden by the current filter or outside the loaded candidates. Show selected in list clears the filter, reaches the correct page and focuses that row; Return to selected home uses the checked subject location. The selected row's action says Selected and remains disabled after unrelated workspace operations.

Rows now carry plain-text Selected home or Preview only badges. Hover/focus highlights matching loaded outlines and the matching visible list row without panning, requesting facts or changing notes. Preview changes update these states in place. `decorateLayer` marks the selected outline with aria-current and its selected address, so a newer browsing label cannot silently replace a frozen identity. Selecting the already active map outline recenters it instead of refetching current facts. A preview of that same key also returns to the selected outline.

`templates/app.html` adds the small selected-home summary and its two controls. `templates/app.css` gives current, preview and hovered rows distinct rules/patterns plus keyboard focus. `tests/check_property_picker.cjs` now covers hidden/offscreen selections, cross-page selected-row navigation, clearing a filter, frozen address preservation, selected-button restoration and preview/hover badges. These controls operate only on the browsing state; comparison ranking, source files and evidence stay intact.


## Keeping nearby candidates aligned with the actual screen

`PropertyMap.loadView` now refreshes the nearby rows before reading or reusing geometry. Panning away therefore removes offscreen candidates even when a later city reply contains no new outlines. The selected-home summary remains available and explicitly says when its row is outside those loaded candidates. `tests/check_parcel_render.cjs` checks that a covered local pan refreshes the list without HTTP. The selected tooltip CSS now uses sufficient specificity to retain its straight red rule and square corners after Leaflet's stylesheet loads.

The isolated browser verified filtering then jumping/focusing the selected row, preview badges, returning without losing an invented unsaved note, offscreen selected-label guidance and empty nearby candidates after panning away. The toolbar remained 44 pixels tall and both 390/320-pixel layouts stayed within their document widths; the phone preview was 284 pixels at a 320-pixel width. The real browser reopened the original 2024 subject, showed 116 checked surrounding outlines/57 nearby candidates, and jumped to its selected row on page five. Those are browsing counts for that observed view. Frozen source facts remained unchanged, and no console errors/warnings were captured in the checked tabs.


## Updating the connected explanation for selected-home clarity

The finder guide explains the permanent label's display-anchor limitation, white halo/key, return control, selected-row recovery and linked highlights. README, the app/resume guides and the complete project breakdown connect those controls to the existing evidence workflow. The learning guide inventories all twenty-one map methods and explains the layer/tooltip lifecycle and selected-versus-browsing identities; the Python inventory remains 157 functions/54 methods. Release status saves observed browser checks separately from native Windows interaction. Current suite summaries now say 267 tests across 34 modules.

The renderer driver additionally activates an already selected invented outline by click and Enter, verifying that both recenter without calling property selection or changing its frozen address. All 267 local tests pass. The selected-home checkpoint `973093a` passed both Windows/Linux jobs in [GitHub run 53055528096](https://github.com/henryrio08/the_red_line/actions/runs/53055528096). Documentation checks matched all source inventories, resolved 316 local links across 29 Markdown files and checked code fences. All six frozen report pairs and three original hashes verify; price history remains three sources/900 groups/900 observations/zero unresolved. The isolated preview was closed and stopped, and the real workspace remains open at the selected subject row.


The final selected-home code/guide checkpoint `8ddf2c9` passed all 267 tests, browser-script syntax and whitespace checks on both Windows and Linux in [GitHub run 53056314447](https://github.com/henryrio08/the_red_line/actions/runs/53056314447). Source inventory, all 316 local documentation links across 29 Markdown files and code fences were checked. All six frozen report pairs, three original hashes and the three-source/900-observation price history remain intact. The isolated test tabs/server were closed; the real map is left at its selected subject row. This documentation-only change records those observed results.


## Checking a complete release workflow through the real local server

`tests/test_app_http.py` starts an actual AppServer on a temporary loopback port with fresh temporary data/output paths. Its empty-install check loads every referenced app asset, reconciles real response lengths, verifies missing-source/empty-library states and rejects foreign-host/origin requests without producing files. It uses no real notes, user reports, publisher requests or fixed local port.

The complete-flow check seeds tiny invented sources through the real checked snapshot downloader, then performs address/parcel search, labels, unavailable exact geometry, real report generation, saved-report lookup, editor generation and an HTTP ZIP download. It verifies every manifest size/hash, the exact original report pair and original UTF-8/BOM/CRLF notes bytes. Wrong-context and malformed notes return readable errors while preserving the earlier packet and all completed files. A second build retains the first immutable report. This extends the existing route doubles and exporter tests by checking how their real response framing, headers, URLs and file bytes fit together.

The server stops and joins its thread before its temporary files are removed, including on test failure. The checks run in the same Windows/Linux CI suite. They establish loopback HTTP integration and downloaded response bytes, separately from browser save dialogs and a native Windows file picker.


## Checking the actual startup command and an occupied port

`tests/test_serve_cli.py` launches the documented Python server command in a subprocess with entirely empty explicit local paths, then reads real loopback status. It checks that publisher updates are disabled by default, missing sources are explicit and startup creates no data/report files. A second command on the same port must exit with the existing readable message while the original server stays available. Invalid ports, automatic intervals and intake intervals must show argparse instructions without a traceback.

Each run chooses a temporary port and stops its owned subprocess with bounded cleanup before removing temporary paths. This checks the command and port behavior independently of browser interactions, including on the Windows/Linux CI runners. The first local run passed; a later Windows CI run exposed the port-ownership issue described below.


## Fixing Windows port ownership before the beta

The real occupied-port check passed locally and on Linux, then failed on Windows in [run 53199161662](https://github.com/henryrio08/the_red_line/actions/runs/53199161662): the second command kept running rather than returning the occupied-port message. The standard HTTP server enables address reuse; on Windows that can allow a second listener to bind the same endpoint. This was a production startup issue, not a reason to relax the test timeout.

`src/serve.py` now disables port sharing explicitly and overrides `AppServer.server_bind`. Before the standard Windows bind, it disables address reuse and sets SO_EXCLUSIVEADDRUSE. Mac/Linux retain their existing address-reuse behavior. Microsoft documents this Windows distinction and exclusive binding in [the socket-option guide](https://learn.microsoft.com/en-us/windows/win32/winsock/using-so-reuseaddr-and-so-exclusiveaddruse). A second instance should now fail through the existing readable startup error while the first remains available.

`tests/test_serve.py` checks the Windows option and ordering before delegation, and the Mac branch without a Windows socket option. The real command regression remains unchanged and will verify the behavior on the Windows runner. The full source inventory now has 157 functions and 55 Python methods; the new method is included in the learning guide.


## Freezing the beta scope and simplifying the first run

`docs/beta-checklist.md` fixes the candidate's scope, lists observed automated acceptance separately from native Windows/dialog/practical-review gates, and gives a repeatable Windows acceptance procedure. `docs/quickstart.md` is the short beginner path: choose the right folder/interpreter, install once, start, obtain missing sources, select a parcel, keep notes and extract a packet. It explains the existing local backup boundary without copying private material into Git. `CHANGELOG.md` summarizes the first candidate and its known limits.

README now points to that short path and corrects the older CLI-search description to include common written words and exact parcel IDs. The app/resume/finder guides have current test counts; the project breakdown explains release scope and process boundaries. The learning guide inventories the new bind method and explains the real HTTP/subprocess tests. Release status records the initial clean-archive pass and the Windows failure/fix while awaiting the final runner result. No new product feature is introduced by these guides.


## Checking restart after exclusive Windows binding

The CLI release check now stops its first owned server and immediately starts the same documented command on the same port. This checks the restart behavior alongside occupied-port rejection. A small context-manager helper keeps startup waiting, captured output and bounded process cleanup identical for both runs. The test count stays at 272; this extends the existing startup scenario rather than creating a mirrored test.

The original exclusive-bind fix and 272-test checkpoint `db6fb06` passed Windows/Linux CI in [run 53199783630](https://github.com/henryrio08/the_red_line/actions/runs/53199783630). The added restart scenario is run again before tagging so that prior success is not substituted for its own result.


## Final local candidate checks

A new clean source archive at `c54dd2f` passed all 272 tests, including stop/restart on the same port, without ignored source data, generated reports or a project environment. It used the installed project dependencies; `pip check` found no broken requirements. All app-script syntax checks passed. The learning inventory covers 157 Python functions/55 methods, and 344 local links across 32 Markdown files and code fences were checked.

All six existing report pairs, three original recorded hashes and six packet manifests still verify. Imported state-price history remains three sources/900 groups/900 observations/zero unresolved. No real notes, report files or sources were changed by these tests. The real preview remains running; all temporary test servers/processes were stopped.

The Windows occupied-port fix passed both platforms at `db6fb06` in [run 53199783630](https://github.com/henryrio08/the_red_line/actions/runs/53199783630). The final restart extension is sent through the same CI before tagging the first local beta candidate. Native Windows browser/file-picker/save and practical packet review remain pending as listed in the fixed checklist.


## Tagged local beta candidate

The first source candidate is [v0.1.0-beta.1](https://github.com/henryrio08/the_red_line/tree/v0.1.0-beta.1), pointing to tested commit `bf898af`. All 272 tests, script syntax and whitespace checks passed on both Windows and Linux in [run 53200100307](https://github.com/henryrio08/the_red_line/actions/runs/53200100307), including the real occupied-port and same-port stop/restart scenarios. The earlier Windows failure was fixed rather than bypassed.

The source archive, dependency consistency, 157-function/55-method inventory, 344 local documentation links across 32 Markdown files and evidence preservation checks passed as recorded above. Six report pairs, three original hashes, six packet manifests and existing state-price history remain intact. Data, reports, notes and environments are excluded from the tag. The real local preview remains running.

This is a local beta candidate. Native Windows browser/file-picker/completed-save and practical packet review remain pending gates to a stable-release claim. The fixed checklist and quickstart explain how to finish those observations; no public deployment or complete live-data feed is claimed. This documentation-only follow-up records the tested tag and final observed results.


## Preparing isolated Windows browser checks

`tests/browser_fixture.py` prepares three invented parcels through the actual snapshot downloader with fake catalog/data responses. It runs the real AppServer on an ephemeral loopback port, with normal report/editor/packet builders. Map geometry is invented at the external-service boundary, and publisher refresh/context acquisition controls are disabled. It adds no test banner to generated report bytes, so original-file checks remain exact. Its server thread stops before temporary files are removed.

`tests/test_browser_fixture.py` verifies checked-source readiness, owner-free geometry, blocked acquisition and a report kept under the temporary root. It runs in the ordinary regression suite independently of browser installation. The optional browser driver will use this fixture on Windows; it does not use a real homeowner's notes, a fixed local port or the development computer's saved evidence.


## Exercising file imports and completed downloads on Windows

`tests/browser_windows.py` is an optional real-browser release driver. It runs only on Windows and uses the isolated fixture, the actual app/editor scripts and real filesystem files. It covers exact search/report creation, Unicode notes download, file-chooser events, keep/replace, same-file repeated imports, empty file selection, malformed/wrong-context/oversize/invalid-UTF-8 rejection, packet-file inputs, completed ZIP saving, exact original/notes/manifest bytes, extracted relative links, phone widths and cancelled property switches. The invalid-encoding case is intentional: silent replacement of bad input bytes must not become an accepted notes copy.

The script records OS/browser versions, the tested commit, completed scenarios, saved-file identities and page errors in result.json. Traces/screenshots and all inputs contain invented evidence only. It blocks external page requests and writes results under ignored reports/browser-checks, with a fresh output directory required. A failed scenario stays failed; screenshots/traces are diagnostic evidence, not a substitute for completing it.

`.github/workflows/windows-browser.yml` adds separate Windows Chromium and Microsoft Edge jobs with a 20-minute limit and seven-day diagnostic artifacts. It reuses the existing pinned Playwright requirement from requirements-retr-browser.txt; normal app installation is unchanged. The workflow is being run before any browser result is claimed. Its automated FileChooser event handling and download.save_as follow [Playwright's chooser](https://playwright.dev/python/docs/api/class-filechooser) and [download](https://playwright.dev/python/docs/downloads) APIs. These establish browser-file integration and completed files, not clicks in native Windows Open/Save dialogs.


## Rejecting invalid UTF-8 without altering notes

The first Windows Chromium browser run reached actual saved JSON, BOM/CRLF import, keep/replace, repeated same-file selection and malformed/context/size rejections. It then exposed invalid UTF-8 being accepted after the browser's permissive File.text decoder replaced the bad byte. A focused regression with a real Blob reproduced that behavior independently of the browser harness.

`templates/notes_editor.js` now reads an ArrayBuffer and uses a fatal UTF-8 TextDecoder before parsing JSON. Pasted input uses the same byte path through its UTF-8 Blob. Invalid encoding therefore takes the existing rejection/preservation path; a valid Unicode replacement character remains allowed. The asynchronous ticket and size limit remain in place. Only newly prepared editors contain this script; frozen older editors retain their original embedded code.

`tests/check_notes_transfers.cjs` adds the invalid-byte/valid-replacement-character regression and updates delayed/file doubles to byte reads. `tests/check_notes_controller.cjs` uses the same byte interface. Existing Unicode/BOM, paste, size, race, draft, download and context checks still pass. The Windows driver also explicitly asserts an emoji in both downloaded fields, so an ASCII stand-in cannot satisfy its Unicode check. Windows reruns will establish the complete browser result after this fix.


## Using the Windows runner's installed Edge

The first Edge job stalled in the browser installer before reaching any app check. The workflow now uses the runner's existing Microsoft Edge installation and records its product version, while Chromium still uses the pinned Playwright browser download. A missing Edge installation fails visibly instead of silently substituting a provider/channel. The [Windows runner inventory](https://github.com/actions/runner-images/blob/main/images/windows/Windows2025-Readme.md#browsers-and-drivers) documents that installed browser. Per-branch concurrency also cancels obsolete new browser runs. This changes test setup, not the normal app or an operator's computer.


## Checking the extracted packet's actual reading structure

After the UTF-8 fix, Windows Chromium completed all import rejections, saved a real packet ZIP and verified its manifest and exact notes/report bytes. The next check looked for the purpose in the observations section, although the product deliberately prints it on the cover. The driver now checks the purpose in the cover and the dated statement in Supplied observations, while checking that literal markup stays text in both places. This corrects the test selector and does not change a generated packet or its content.


## Saving the completed Windows browser evidence

`docs/windows-browser-checks.md` records the fourteen completed scenarios in both Windows channels, versions, actual file sizes/notes identity, repeat commands and the explicit native-dialog limit. `docs/notes-transfer-checks.md` now starts with that January 1 checkpoint while retaining older dated records. The beta checklist distinguishes completed Windows browser/file-input/download automation from unobserved OS dialog clicks and desktop review.

The app, notes, resume, quickstart, README and release guides link to the new result. The whole-project breakdown explains the file-decoder boundary; the learning guide explains each driver helper and updates the current test/module count. CHANGELOG records the decoding fix under Unreleased, preserving the original beta tag. The browser workflow skips documentation-only changes but retains manual dispatch, so saving explanations does not continually repeat browser installs and diagnostics.

At `e9c12ef`, both browser jobs passed in run 53201751400 and the 273-test regression passed Windows/Linux in run 53201751295. Downloads and traces use invented evidence only; no real source, saved report or notes file was used for the browser test.


## Final Windows browser verification record

The final code/workflow checkpoint `dec758e` again passed all fourteen scenarios in both Windows browser channels in [run 53202432107](https://github.com/henryrio08/the_red_line/actions/runs/53202432107). Chromium 161.0.8219.4 and Edge 159.0.4402.55 each saved the same 438-byte notes JSON, completed their own ZIP download and reconciled all five manifest files and exact supplied/original bytes. Neither reported page errors or attempted external page requests. Native OS dialog clicks remain unverified, as explicitly recorded by the driver.

All 273 ordinary tests passed Windows/Linux in [run 53202432109](https://github.com/henryrio08/the_red_line/actions/runs/53202432109). A clean source archive at that checkpoint also passed all 273 locally without ignored data/reports or an environment, using the installed dependencies. Script syntax and dependency consistency passed. The source inventory remains 157 Python functions/55 methods; 361 local links across 33 Markdown files and code fences were checked.

All six original app report pairs, three recorded original hashes and six existing packet manifests verify. Real state-price history remains three sources/900 groups/900 observations/zero unresolved. Browser files/artifacts contain invented evidence only. The real preview remains running and temporary test processes have stopped. This documentation-only follow-up records those results and clarifies the current editor/remaining native-dialog gates.


## Probing actual native Windows dialog capability

`tests/native_windows_dialogs.py` starts a headed browser in its own temporary profile and attaches through the documented CDP no-defaults option. The profile asks before downloads; no file-chooser interception, set_files or download.save_as is used. The first probe clicks the editor's file input and download control, then searches only for visible native common dialogs owned by that exact browser process. It records dialog/window/control metadata and a nonblank native screenshot before clicking Cancel through Windows UI Automation. Notes and the empty destination folder must remain unchanged.

The probe uses only the invented browser fixture and temporary files. A missing desktop, missing dialog, blank capture, wrong owner or incomplete action is a failure rather than a native-dialog pass. Browser cleanup targets only the process it launched. `requirements-native-windows.txt` pins the optional Windows UI Automation and screenshot tools; neither is required for normal app use. See [pywinauto's desktop requirements](https://pywinauto.readthedocs.io/en/latest/remote_execution.html) and [Playwright's CDP attachment API](https://playwright.dev/python/docs/api/class-browsertype#browser-type-connect-over-cdp). These explain the probe's setup, not an observed pass; the runner result is checked before expanding the scenarios.

`.github/workflows/windows-native-dialogs.yml` runs that capability probe on a Windows runner, initially with its installed Edge browser. It records session/interactivity metadata, installs only the optional test requirements and keeps invented native-dialog screenshots/control records for seven days. Its ten-minute timeout and per-branch concurrency bound obsolete attempts. The existing headless browser and ordinary regression jobs stay independent. No successful native result is inferred from workflow setup alone.

The first native probe saw an interactive runner session but did not locate a visible enabled common dialog under the owned browser PID. No native pass was claimed. Failure diagnostics now collect UIA/Win32 window metadata for that browser or common dialogs. A whole-desktop failure capture is limited to the dedicated GitHub Actions runner; it is not taken on a developer's local desktop. These diagnostics distinguish a missing dialog from an ownership/provider mismatch before any further native action is attempted.

The native screenshot confirmed a real Open dialog. Win32 could enumerate it, but UIA's desktop enumeration omitted it and Edge hosted it in a different PID from the top-level browser. The native selector now enumerates visible common dialogs through Win32 and requires an owner-window chain or process-descendant chain back to the launched test browser. It records that proof before acting. It never chooses an unrelated dialog merely because its title says Open or Save As. Native controls are then addressed by their Windows control IDs. This corrects test-process ownership, not the application or Windows security settings.

The next probe completed a real native Open cancellation and confirmed that notes were preserved. Its Save As diagnostic showed Edge's Downloads panel asking Open / Save as / Save before any OS dialog exists. The driver now clicks the visible, enabled Save as button inside the exact launched browser's accessibility tree, then waits for and verifies the owned Windows common dialog as before. It records that intermediate browser-panel action separately. This follows the observed browser flow; it does not substitute automatic download saving or choose an unrelated desktop button.

The next run reached and cancelled the owned native Save As dialog. Its only unexpected destination entry was Edge's unfinished `.crdownload`, rather than a completed JSON file. The expanded native driver checks cancellation last, records such partial browser state separately, verifies the completed-file set is unchanged, and shuts down only its owned browser afterward. It does not delete a partial file to manufacture a cancellation pass. Captured Windows controls confirmed the Open filename Edit ID is 1148 and Save As uses 1001.

`tests/native_windows_dialogs.py` now exercises the actual map-to-report/editor flow, native Unicode-path JSON saving, Open-file keep/replace/repeated imports, BOM/CRLF, six rejected input classes, native packet-file selection and ZIP saving. It verifies completed filesystem bytes, exact supplied/original bytes, every manifest entry and extracted relative links, plus preservation of an earlier packet after rejection. Only fresh invented artifact paths may be entered, and saves refuse existing destinations. Browser APIs still drive the app's ordinary page controls; all file selection, native cancellation and Save As confirmation use the owned Windows controls. The workflow now runs this expanded check in both headed Chromium and Edge. Results remain pending until both jobs finish.

`docs/native-windows-dialogs.md` explains each native scenario, broker-process ownership, the Edge download panel, partial-versus-completed files, optional dependencies and safe repeat commands. It separates native Windows Server execution from a person's Windows 11 review. The learning guide now explains each driver helper and why a visible dialog, a Save click and a completed file are separate boundaries. The consolidated production inventory and ordinary test counts are unchanged; the expanded native result will be recorded only after observation.

The expanded run saved and validated Unicode notes through Edge's native Save As, then exposed a filename-entry problem in the test tool: pywinauto 0.6.9 allocates its text buffer using Python character count, which can undersize a Windows UTF-16 string containing an emoji. The captured Open error showed extra characters after the intended filename; Chromium's save also did not produce its expected path. The driver now sends the complete Unicode string through pywin32's native WM_SETTEXT marshalling and reads the actual Edit value back for exact equality before clicking Open/Save. This fixes native test entry, not the app's already strict UTF-8 import. The [pinned tool implementation](https://github.com/pywinauto/pywinauto/blob/0.6.9/pywinauto/controls/win32_controls.py#L799) explains the explicit buffer size. The original Unicode filename remains in the test instead of replacing it with an ASCII-only case.

The filename readback uses the Edit wrapper's WM_GETTEXT-based `text_block`, not GetWindowText. [Microsoft documents](https://learn.microsoft.com/en-us/windows/win32/api/winuser/nf-winuser-getwindowtextw) that GetWindowText does not read another process's Edit text. The first readback correctly stopped before clicking but used that unsuitable API. The revised check records the actual entered value before asserting exact equality, preserving diagnostics if entry ever differs again.

The README's current project status now uses the observed 273-test/37-module count and links to the native verification guide; its old 200-test line was stale. The native guide also explains the UTF-16 entry and WM_GETTEXT readback boundary with links to the tool implementation and Microsoft documentation. Historical dated result entries retain their original counts and limits.

The readback then matched the entire intended path, but both browsers saved their original suggested filename: WM_SETTEXT changed the visible Edit without updating the newer dialog's internal filename selection. The driver now selects/replaces the text through EM_REPLACESEL, the same edit operation used by the tool's helper, with pywin32 handling the Unicode string instead of the undersized manual buffer. Exact native readback and exact completed-path verification remain required. A timeout now also reports invented destination names, making any future mismatch visible directly in the result. The native guide records this distinction; closing the dialog alone never counts as a completed chosen-path save.

The whole-project breakdown now explains the native boundary in one place: actual Windows controls, broker ownership, Unicode filename entry, exact completed bytes, cancellation and temporary download state. The detailed helper reference remains in the learning guide/native guide, so understanding this release check does not require following every diagnostic commit.

Edge then completed native notes/ZIP saves, Unicode-path keep/replace/repeated Open imports, all six invalid-file rejections and extracted-packet verification. The next driver assertion mistakenly treated the verifier's extracted folder as an unexpected saved file. The expected directory entries now include that verified extraction folder, while cancellation's completed-file set counts files only. This is a test-accounting correction; no generated packet, application behavior or completed-file requirement changed.

Chromium also completed all native imports and exact-byte saved-packet checks. It exposed a synchronization gap in the rejection check: a native dialog can close before the browser receives its file-selection event. The driver now waits for the workspace to display `wrong-subject.json` before requesting the next packet, as it already does for the valid notes selection. This ensures the test actually submits the new chosen file instead of racing the previous valid selection. The product's explicit file-selection and validation rules are unchanged.


## Saving the completed native Windows results

Both headed channels passed twelve scenarios with fifteen actual owned native-dialog actions at `630cfb1` in run 53207045376. Both also passed the fourteen-scenario headless driver and the 273-test Windows/Linux regression at that same source checkpoint. The optional driver’s fixes did not change production application code. Normal app dependencies, saved evidence and the old beta tag remain unchanged.

| File | Explanation of this update |
| --- | --- |
| `docs/native-windows-dialogs.md` | Saves the observed OS/browser versions, action/scenario counts, chosen Unicode filenames, notes/ZIP identities, cancellation partial-file distinction, CI links and repeat instructions. The record outlives seven-day artifacts. |
| `docs/notes-transfer-checks.md` | Adds the new native checkpoint above the older headless and Mac records, preserving dated history. |
| `docs/windows-browser-checks.md` | Points readers to the separate native result while retaining the headless driver’s narrower API meaning. |
| `docs/beta-checklist.md` | Marks native Open/Save automation observed and retains personal Windows 11, printing and practical-review gates. |
| `docs/release-status.md` | Updates current capability limits/milestones and records all three passed workflows plus evidence preservation. |
| `README.md` | Links the completed native result and corrects the current regression count. |
| `docs/quickstart.md` | Distinguishes completed native automation from the remaining personal-desktop review without adding runtime dependencies. |
| `docs/next-session.md` | Gives the next session the current verification boundary rather than asking it to redo native capability discovery. |
| `docs/local-app.md` | Links native results in the current workflow and adds an explicit follow-up superseding older dated gaps. |
| `docs/notes-editor.md` | Separates the two completed Windows drivers from practical desktop review. |
| `docs/project-breakdown.md` | Explains the full native boundary in one place and updates the current remaining-work paragraph. |
| `docs/learning-guide.md` | Inventories the native helper functions and clarifies that the headless driver alone does not operate Windows dialogs. |
| `CHANGELOG.md` | Records the native checks under Unreleased while preserving the original tagged candidate’s history. |

Local verification also passed all 273 tests, a clean source archive run, browser-script syntax and dependency consistency. The production inventory remains 157 top-level Python functions and 55 methods. All six existing report pairs, three pinned original hashes and six packet manifests verify; real state-price history is still three sources/900 groups/900 observations/zero unresolved. The existing preview continues answering on port 8767. The native fixtures used only invented files and separate Windows processes; no real report or notes entered them.

The final documentation check verified 35 tracked Markdown files, 394 local file links and paired code fences. The older learning-guide picker paragraph now explicitly identifies its December 25 scope and links to the completed native follow-up instead of presenting that historical gap as current.
