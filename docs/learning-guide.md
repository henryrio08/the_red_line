# Learn the current code

Updated January 1, 2027. This guide describes the local property-evidence app and the separate lending-map pipeline: versioned city snapshots, address lookup, historical cards, physical comparison homes, location/condition review, notes and evidence ZIPs. The app adds saved reports, map preparation, snapshot changes, optional publisher checks, public monthly state-price imports and a dated national mortgage benchmark. The comparison cohort covers one-unit residential parcels. D5 remains the individually reviewed local archival description; other areas retain their geographic coverage and scoped broader context. The full product's remaining source, hosting and research work is recorded in [release status](release-status.md).

Start with the [complete project breakdown](project-breakdown.md) for a connected explanation without the chronological detail. Use this guide as the function/concept reference and keep the [file walkthrough](file-guide.md) beside the source when studying a specific change.

## What actually runs

There are two entry points. The command-line pipeline produces the lending map and remains independently reproducible. `src/serve.py` runs a loopback HTTP server for the property app. Its `LocalApp` service calls the same checked report, geography, editor and packet builders. An optional worker checks publishers while that server runs. There is no database or account system. Frozen report files and immutable snapshots are the stored record; the local browser interface does not silently rewrite them.

```mermaid
flowchart TD
    R[Raw HMDA CSV] --> E[explore.py: optional inspection]
    R --> P[prepare_hmda.py: apply cohort rules]
    P --> C[Cohort CSV and exclusion audit]
    C --> S[summarize_tracts.py: count by tract]
    S --> T[Summary CSV and metadata]
    B[Census public service] --> D[download_boundaries.py]
    D --> G[Cached GeoJSON and provenance]
    T --> J[join_boundaries.py]
    G --> J
    J --> M[Joined GeoJSON and audit]
    M --> V[build_map.py]
    H[templates/map_panel.html] --> V
    V --> O[Local HTML report and metadata]
```

`src/hmda.py` supplies shared definitions and checks. Other scripts import them instead of maintaining separate cohort rules. The [Windows checklist](next-session.md) runs the diagram from top to bottom. Each program's `--help` describes its options. Boundaries and summaries can be prepared independently, but both must exist before the join. The builder needs the completed join. Editing source does not update an existing report: rerun the affected steps.

The property branch is independent of the HMDA branch:

```mermaid
flowchart LR
    A[City public catalog and data API] --> B[download_properties.py]
    C[property_sources.py: fields and ID rules] --> B
    Q[sales_periods.py: raw flags and date coverage] --> B
    Q --> E
    B --> D[Versioned local CSV snapshots and audits]
    D --> E[property_lookup.py: search and select parcel]
    F[templates/property_report.html] --> E
    E --> G[Property HTML and source-facts JSON]
    H[City parcel geometry and Mapping Inequality areas] --> I[download_history.py]
    I --> J[Versioned geographic snapshots]
    J --> K[neighborhood_history.py: polygon intersections]
    L[content/history_context.json: reviewed prose and citations] --> K
    K --> E
    D --> M[comparison_homes.py: select and rank physical matches]
    N[Annual comparison rule JSON] --> M
    M --> P[comparison_view.py: facts and signed differences]
    P --> E
    M --> U[prepare_comparison_locations.py: displayed parcel geometry]
    U --> J
    J --> W[comparison_review.py: distances and recorded-fact checks]
    M --> W
    W --> X[review_view.py: disclosures and evidence questions]
    X --> E
    G --> EP[build_evidence_packet.py: validate frozen report and package]
    G --> NE[build_notes_editor.py: checked report context]
    NE --> NF[Offline browser form: notes_editor.html and JS]
    NF --> EN[Downloaded local notes JSON]
    EN --> EP
    EP --> EV[packet_view.py and evidence_packet.html]
    EV --> EO[Printable summary and portable ZIP with full audit]
```

The city property dictionary's tract field has an older geographic vintage. Property history therefore uses the exact taxkey's parcel polygon directly against the 1937 archival polygons. It is not joined to the county lending tracts. Property snapshots omit owner names and owner mailing addresses. Address lookup is available through both the CLI and the local browser app. The app calls `LocalApp.search` against checked local snapshots and builds frozen reports after exact parcel selection.

## Trace one record

Imagine a synthetic 2024 Milwaukee County home-purchase application that passes every cohort condition and has action code `3`, meaning denied.

1. Preparation checks headers and row structure, then evaluates cohort conditions in order. A failure excludes the record and records the first failed filter. A pass writes it into the cohort CSV.
2. Summarization counts it in the county and under its tract. Without a usable tract identifier, it goes into the unlocated group while staying in the county denominator.
3. The join attaches tract counts to the matching Census polygon. Unmatched identifiers remain in the audit rather than disappearing.
4. The builder validates totals and uses display fields to render the polygon, popup, and table.

A tract with 18 originations, one approval not accepted, and three denials has `18 + 1 + 3 = 22` decisions. Its denial rate is `3 / 22`, about 13.64%. Withdrawn and incomplete applications are outside this denominator. Exactly 20 decisions meets the default display threshold.

For a tract with 18 decisions, the observed rate remains in the analytical summary but its display rate is missing. A polygon with no eligible decisions also has a missing rate, with a different status. Neither case is a measured zero-percent denial rate. The threshold addresses small samples; it does not itself establish statistical reliability or privacy.

## Every source function

These are all top-level functions in the current Python source files. VS Code's Go to Definition helps follow calls into their implementations. Property acquisition is a separate branch from the completed lending-map pipeline.

| File | Function | Job and reason |
| --- | --- | --- |
| `download_retr_monthly.py` | `download_month` | Use the observed year/month/XML controls, validate the completed download, retain an acquisition audit and import checked city data. |
| `download_retr_monthly.py` | `run_download` | Open an isolated visible browser, wait for operator agreement acceptance and process one selected recording month. |
| `download_retr_monthly.py` | `main` | Validate browser/month arguments and report cancelled or failed downloads without claiming success. |
| `import_retr.py` | `save_import` | Publish a completed selected snapshot and checked pointer atomically; shared by small and monthly imports. |
| `import_retr_monthly.py` | `recording_month` | Validate an explicit completed recording month; do not substitute the conveyance month. |
| `import_retr_monthly.py` | `read_monthly` | Stream and validate the full bounded statewide XML, returning whole city-containing returns and original-byte identity. |
| `import_retr_monthly.py` | `import_monthly` | Build a scoped monthly selected snapshot only after full-file validation and stable-file checks. |
| `import_retr_monthly.py` | `main` | Accept input/month/output arguments and show a useful failure without publishing partial results. |
| `hmda.py` | `check_columns` | Reject missing or repeated CSV headers before counting. |
| `hmda.py` | `check_row` | Detect malformed row lengths and unknown outcome codes. |
| `hmda.py` | `is_cohort_member` | Apply shared cohort conditions consistently. |
| `hmda.py` | `decision_summary` | Return outcome counts and a defined-or-missing rate. |
| `hmda.py` | `has_usable_tract` | Check ID syntax and county prefix; actual polygon matching happens later. |
| `hmda.py` | `file_sha256` | Identify the exact bytes an audit describes. |
| `hmda.py` | `write_json` | Write readable metadata without invalid NaN values. |
| `hmda.py` | `check_output_paths` | Prevent outputs from overwriting inputs or each other. |
| `explore.py` | `print_decision_summary` | Print outcomes and their denominator for inspection. |
| `explore.py` | `main` | Parse options, inspect the CSV, and print diagnostic summaries. |
| `prepare_hmda.py` | `prepare` | Validate and filter records; save the cohort and exclusion audit. |
| `prepare_hmda.py` | `main` | Connect CLI paths to preparation and report failures. |
| `summarize_tracts.py` | `summarize` | Verify the input pair, aggregate outcomes, apply the display cutoff, and reconcile totals. |
| `summarize_tracts.py` | `main` | Parse paths and the minimum-decision option. |
| `download_boundaries.py` | `index_boundaries` | Validate and index unique county polygons by tract ID. |
| `download_boundaries.py` | `request_json` | Fetch JSON over HTTPS with certificate verification. |
| `download_boundaries.py` | `download` | Reuse a verified cache or fetch and save a validated snapshot. |
| `download_boundaries.py` | `main` | Parse the output path and refresh option. |
| `join_boundaries.py` | `counter_from_summary` | Validate aggregate counts/rates and return counters for reconciliation. |
| `join_boundaries.py` | `parse_summary_row` | Validate one tract's counts, rate, and display status. |
| `join_boundaries.py` | `join` | Attach summaries to polygons; audit mapped, unmatched, and unlocated counts. |
| `join_boundaries.py` | `main` | Parse the join's input/output paths and invoke it. |
| `build_map.py` | `validate_map_inputs` | Reject inconsistent versions, geography, counts, and display fields. |
| `build_map.py` | `style_feature` | Choose polygon colors and line styles from display status and rate. |
| `build_map.py` | `geometry_points` | Walk nested coordinates to supply points for initial map bounds. |
| `build_map.py` | `build` | Validate the join, fill the template, and save HTML and report metadata. |
| `build_map.py` | `main` | Parse report paths and invoke the builder. |
| `parcel_cache.py` | `json_bytes` | Encode finite deterministic JSON for bounded cache files and byte identity. |
| `parcel_cache.py` | `view_key` | Identify one exact validated geographic window without raw coordinates in filenames. |
| `parcel_cache.py` | `contains_bounds` | Require a single checked envelope to contain the full viewport. |
| `parcel_cache.py` | `buffered_bounds` | Add a bounded 20% cushion per side for nearby movement. |
| `parcel_cache.py` | `request_parcel_json` | Bound browsing-only HTTPS reads and socket waits, including incomplete transfers. |
| `parcel_cache.py` | `validate_saved_view` | Recheck cache source/date/counts/fields and actual polygon intersections. |
| `parcel_cache.py` | `launch_refresh` | Start the one allowed daemon browsing worker. |
| `property_map.py` | `map_bounds` | Validate one finite Milwaukee-area geographic envelope. |
| `property_map.py` | `browse_parcels` | Reconcile a bounded city response and filter exact intersections without owner fields. |
| `property_map.py` | `map_context` | Project checked history/lending layers without analytical low-count rates. |
| `property_sources.py` | `fetch_action` | Read successful public CKAN responses over verified HTTPS. |
| `property_sources.py` | `read_resource` | Verify the pinned resource, complete-copy flag, and catalog reuse terms; retain source provenance. |
| `property_sources.py` | `normalize_taxkey` | Preserve parcel IDs as text, accepting ten digits or their 3-4-3 grouping. |
| `property_sources.py` | `site_address` | Assemble a site address while preserving its number range and suffix. |
| `download_properties.py` | `validate_page` | Check schema, exact counts, page shape, and ordered API row IDs. |
| `download_properties.py` | `load_snapshot` | Resolve and verify the latest completed local property/sales snapshot. |
| `download_properties.py` | `download` | Save a checked immutable snapshot and advance its latest pointer only on success. |
| `download_properties.py` | `main` | Select a source, refresh options, and progress output. |
| `sales_periods.py` | `sales_definition` | Require an explicitly supported integer sales year and return its source contract. |
| `sales_periods.py` | `vacant_status` | Interpret that year's declared raw flags while retaining unknowns. |
| `sales_periods.py` | `profile_sales` | Check dates and IDs, count observed coverage/missing values, and retain future anomalies. |
| `property_finder.py` | `address_tokens` | Normalize common direction/street words for matching without rewriting displayed records. |
| `property_finder.py` | `address_matches` | Match ordered word prefixes with omitted direction/suffix words allowed. |
| `property_finder.py` | `parcel_keys` | Bound and normalize one unique batch of up to 500 exact parcel IDs. |
| `property_finder.py` | `read_labels` | Project only requested address/year/state fields; keep missing and duplicate records explicit. |
| `property_lookup.py` | `search_properties` | Return conservative address or exact parcel-ID candidates and their full count without silently choosing a parcel. |
| `property_lookup.py` | `find_property` | Require exactly one property record for a parcel ID. |
| `property_lookup.py` | `recorded_sales` | Keep nonfuture matching events in the selected year and sort by date/API row ID. |
| `property_lookup.py` | `number_label` | Format recorded numbers and label missing or unestablished values. |
| `property_lookup.py` | `build_report` | Verify snapshots and produce one escaped HTML report plus source-facts JSON. |
| `property_lookup.py` | `main` | Run address search or parcel report mode from CLI options. |
| `history_sources.py` | `request_json` | Fetch public geometry JSON using verified HTTPS and reject source error objects. |
| `history_sources.py` | `polygon_geometry` | Validate Milwaukee longitude/latitude polygon geometry without silently repairing it. |
| `history_sources.py` | `collection_features` | Require complete GeoJSON features and a compatible coordinate declaration. |
| `history_sources.py` | `index_archive` | Verify unique historical areas, city identity, grades, categories, and shapes. |
| `history_sources.py` | `validate_parcels` | Verify exact parcel IDs while preserving zero/multiple matches as distinct states. |
| `history_sources.py` | `snapshot_directory` | Locate the archive or selected parcel's versioned cache. |
| `history_sources.py` | `save_snapshot` | Save geometry and metadata before advancing the latest pointer. |
| `history_sources.py` | `load_snapshot` | Verify cached geometry, source identity, vintage, and checksum. |
| `history_sources.py` | `download_archive` | Acquire and validate the pinned Milwaukee 1937 archive. |
| `history_sources.py` | `download_parcel` | Check queried object IDs against returned parcel polygons and retain geometry timestamps. |
| `download_history.py` | `main` | Prepare the archive and optional selected parcel from CLI arguments. |
| `neighborhood_history.py` | `load_context` | Check reviewed narrative content, map vintage, and citations. |
| `neighborhood_history.py` | `intersect_areas` | Compute all historical area shares, union coverage, and boundary-review information. |
| `neighborhood_history.py` | `share_label` | Format approximate shares without hiding tiny positive overlaps. |
| `neighborhood_history.py` | `build_history` | Combine prepared local geography and scoped, deterministic narratives with provenance. |
| `neighborhood_history.py` | `render_cards` | Escape historical text and citations for the property report. |
| `comparison_homes.py` | `numeric_value` | Parse finite numbers and integer counts without replacing unknown values with zero. |
| `comparison_homes.py` | `default_rules` | Select the tracked settings for the chosen supported sales year. |
| `comparison_homes.py` | `load_rules` | Validate the supported cohort, declared ordering, and editable physical windows. |
| `comparison_homes.py` | `csv_rows` | Stream rows while checking headers and CSV structure. |
| `comparison_homes.py` | `physical_features` | Read consistent subject/candidate MPROP characteristics and identify unresolved fields. |
| `comparison_homes.py` | `json_numbers` | Convert internal decimals to finite JSON numbers while retaining raw source strings separately. |
| `comparison_homes.py` | `physical_differences` | Calculate signed candidate-minus-subject differences and relative area differences. |
| `comparison_homes.py` | `evaluate_sale` | Attribute a sale to its first exclusion or its physical matching pool. |
| `comparison_homes.py` | `build_comparisons` | Reconcile every sale, choose one eligible sale per parcel, and retain the full ranked pool and rule/input identities. |
| `comparison_view.py` | `difference_label` | Show signed physical differences, with zero represented as an exact recorded match. |
| `comparison_view.py` | `render_candidate` | Present physical facts before deeper review, with named tables and screen/print repeat-sale details. |
| `comparison_view.py` | `render_comparisons` | Render the subject state, bounded display, and complete selection-rule explanation for screen and print. |
| `report_sections.py` | `render_disclosure` | Reuse one owned, already-escaped evidence body in collapsible screen and always-visible print presentations. |
| `comparison_review.py` | `parcel_location` | Load a checked exact parcel and calculate its full projected centroid, keeping missing/ambiguous states distinct. |
| `comparison_review.py` | `record_checks` | Compare sale/current counts and years without inferring condition or renovation. |
| `comparison_review.py` | `build_review` | Add a separate displayed-only distance/record audit while preserving all physical selections and ranks. |
| `prepare_comparison_locations.py` | `prepare_locations` | Download only subject/displayed parcel geometry into immutable local caches. |
| `prepare_comparison_locations.py` | `main` | Select matching sales/rule inputs, verify hashes, and prepare locations. |
| `review_view.py` | `geometry_dates` | Format known source milliseconds in UTC, leaving unknown source dates unresolved. |
| `review_view.py` | `render_location_source` | Show source states, geometry dates, retrieval times and versions. |
| `review_view.py` | `render_candidate_review` | Render approximate distance, named record-check tables, unresolved condition and matching screen/print source details. |
| `review_view.py` | `render_review_overview` | Present the subject's unresolved condition and printable questions for sourced evidence. |
| `evidence_packet.py` | `require` | Raise readable validation errors before an export is published. |
| `evidence_packet.py` | `validate_report` | Reconcile report identity, year, source/audit counts, displayed review, condition labels, and distance inputs. |
| `evidence_packet.py` | `read_report` | Freeze exact original HTML/JSON bytes and verify their pair/filename identity. |
| `evidence_packet.py` | `select_comparisons` | Keep all displayed homes or an explicit ordered subset with disclosed omissions. |
| `evidence_packet.py` | `validate_notes` | Apply the shared authoritative notes schema to an in-memory document without mutation. |
| `evidence_packet.py` | `load_notes` | Check bounded dated/referenced notes as unverified data without following references. |
| `evidence_packet.py` | `packet_data` | Copy organized evidence, notes, questions and selections without mutating the frozen report. |
| `packet_view.py` | `source_link` | Render safe web citations and escape other references as plain text. |
| `packet_view.py` | `render_packet_comparison` | Pair six labeled physical values with signed differences, retaining original rank, sale context and unresolved review. |
| `packet_view.py` | `render_packet_history` | Preserve historical scope, coverage, prose and safe citations. |
| `packet_view.py` | `render_packet_notes` | Distinguish supplied observations and their dates/references from recorded city facts. |
| `packet_view.py` | `render_packet` | Fill an offline print summary with explicit coverage, omissions, evidence questions and source dates. |
| `build_evidence_packet.py` | `build_packet` | Stage and verify a complete versioned folder/ZIP with exact source files and manifest. |
| `build_evidence_packet.py` | `main` | Parse report/subset/notes/output options and print the resulting paths. |
| `build_notes_editor.py` | `editor_context` | Build allowed parcel labels, shared schema, defaults, and a report/subset-scoped browser draft identity. |
| `build_notes_editor.py` | `build_editor` | Safely embed local editor data/script and publish exact adjacent reference files atomically. |
| `build_notes_editor.py` | `main` | Parse report, subset, preload, and output choices; print the editor path. |
| `import_retr.py` | `field` | Require one selected XML leaf; reject missing/ambiguous structure. |
| `import_retr.py` | `source_date` | Retain raw MM-DD-YYYY dates with frozen accepted/missing/invalid/future states. |
| `import_retr.py` | `source_amount` | Keep exact decimal amounts and zero/missing/invalid distinctions. |
| `import_retr.py` | `review_flags` | Recompute review conditions from selected fields and frozen date states. |
| `import_retr.py` | `parse_export` | Project public XML into owner-free returns with complete nested parcels and review codes. |
| `import_retr.py` | `import_export` | Publish a separate selected snapshot and pointer without copying original owner-bearing XML. |
| `import_retr.py` | `load_import` | Verify selected JSON and its fixed import contract. |
| `import_retr.py` | `select_records` | Filter bounded accepted-date city returns while preserving whole-return prices. |
| `import_retr.py` | `main` | Import an explicit file/selection into a configured local folder. |
| `retr_history.py` | `record_signature` | Recognize selected source content without derived cutoff labels or parcel-order noise. |
| `retr_history.py` | `history_records` | Expose every observed variant at the saved cutoff with explicit unresolved conflicts. |
| `retr_history.py` | `merge_observations` | Accumulate overlaps/variants without electing a current price or deleting omitted records. |
| `retr_history.py` | `save_history` | Stage immutable checked observation history and atomically update its pointer. |
| `retr_history.py` | `load_history` | Verify the history contract and checksum before displaying/extending it. |
| `watch_retr.py` | `fingerprint` | Inspect a regular directory entry without following symlinks. |
| `watch_retr.py` | `stable_bytes` | Bound reads and verify file identity/size/time before, during and after reading. |
| `conveyances.py` | `conveyance_date` | Validate explicit source dates at a frozen cutoff without guessing legacy years. |
| `conveyances.py` | `read_conveyances` | Preserve raw date/type observations and require distinct exact parcel keys. |
| `conveyances.py` | `profile_conveyances` | Reconcile accepted/missing/unsupported/future dates and count observed months/codes. |
| `conveyances.py` | `watch_rows` | Filter accepted observations and return bounded month-ordered rows. |
| `snapshot_changes.py` | `indexed_rows` | Require distinct valid source identities before comparing versions. |
| `snapshot_changes.py` | `compare_snapshots` | Reconcile additions/removals/revisions without treating newly seen rows as new sales. |
| `snapshot_changes.py` | `save_changes` | Stage a separate versioned change audit. |
| `snapshot_changes.py` | `main` | Choose dataset and explicit before/after snapshot IDs for a local comparison. |
| `mortgage_rates.py` | `parse_pmms` | Require one labeled source date and each fixed-term national rate. |
| `mortgage_rates.py` | `fetch_pmms` | Fetch the bounded official HTTPS page with trusted certificates. |
| `mortgage_rates.py` | `load_pmms` | Verify source bytes and parsed values in a saved benchmark. |
| `mortgage_rates.py` | `download_pmms` | Keep a new immutable benchmark only after structure/date/value validation. |
| `mortgage_rates.py` | `main` | Print the dated national benchmark or explicitly refresh it. |
| `serve.py` | `main` | Start the loopback app with local paths and optional publisher-check interval. |
| `local_mortgage_rates.py` | `reported_rate` | Separate numeric zero, missing, exempt, NA and invalid/out-of-range rates. |
| `local_mortgage_rates.py` | `summarize_group` | Calculate unweighted means/medians only at the chosen reported-rate minimum. |
| `local_mortgage_rates.py` | `summarize_local_rates` | Audit a fixed 2024 product and reconcile county/tract/unlocated counts. |
| `local_mortgage_rates.py` | `build_local_rates` | Publish an immutable derived summary and checksum pointer. |
| `local_mortgage_rates.py` | `load_local_rates` | Verify cached bytes, product identity and unchanged raw input. |
| `local_mortgage_rates.py` | `main` | Select local paths and display minimum for historical analysis. |

Executable scripts have a `main`; shared helper modules do not. The `if __name__ == "__main__"` guard runs it when you execute that file, while letting tests import functions without launching the CLI.

## Python concepts used here

**Strings and codes.** CSV values begin as strings. Compare action codes to `"3"`, not `3`. Geographic IDs stay strings to preserve leading zeroes. Convert actual numeric quantities, such as counts, when calculation requires it.

**Dictionaries, counters, and sets.** A CSV row maps headers to values; `row["action_taken"]` reads one. `Counter` groups outcomes and supplies zero for an absent key. `defaultdict(Counter)` creates a counter for each new tract. Sets and `frozenset` express allowed values. A frozen set cannot change in place.

**Functions and constants.** Parameters name inputs; arguments are the values passed in a call. A returned dictionary can become another function's input. Explicit paths let tests use temporary files. Constants such as `YEAR` and `COHORT_ID` describe the fixed analysis.

**Loops and filtering.** `for` visits records or conditions. `break` stops its loop. Preparation uses `for/else`: the `else` runs only when no filter broke the loop, meaning every condition passed. Filter order determines which exclusion receives credit when multiple conditions fail.

**Paths and formats.** `pathlib.Path` builds paths across Windows and macOS. CSV holds tabular records; JSON holds nested metadata. GeoJSON is JSON with standardized geographic objects. Python's `None` becomes JSON `null`, distinct from zero.

**Errors and temporary files.** A raised `ValueError` stops invalid work. The CLI presents a readable error and nonzero exit status. Temporary files hold incomplete exports before final replacement. Output pairs are separate replacements, so downstream checks also verify they belong together.

**Checksums and provenance.** SHA-256 identifies changed bytes or mismatched file/audit pairs. It does not establish that published data are accurate or a research conclusion is valid. Metadata also records sources, retrieval times, versions, and counts.

## Where the web code lives

Folium converts Python map instructions into HTML and JavaScript using Leaflet. The browser receives aggregate tract data, not application-level records. Map libraries still need internet access.

`templates/map_panel.html` contains HTML for the sidebar/table, CSS for appearance and responsive layout, and a small JavaScript search handler. HTML describes elements, CSS styles them, and JavaScript reacts to typing. Python's `string.Template` replaces dollar-sign placeholders with validated counts and generated markup. Preserve those placeholders when editing text.

Edit the template or builder rather than the generated report, because rebuilding replaces it. Escaping source labels prevents text containing HTML from becoming unintended page markup.

## Files to edit versus regenerate

| Kind | Location | Treatment |
| --- | --- | --- |
| Source/presentation | `src/`, `templates/` | Edit deliberately and commit. |
| Checks | `tests/` | Protect meaningful rules with small invented records and polygons. |
| Docs/configuration | `docs/`, README, plan, requirements, ignore/editor settings, `data/README.md` | Commit and keep aligned with the code. See the file walkthrough for configuration details. |
| Original downloads | `data/raw/` | Preserve original bytes locally; document acquisition. Ignored except placeholders. |
| Derived datasets | `data/processed/` | Regenerate after relevant changes. Ignored except placeholders. |
| Browser outputs | `reports/` | Rebuild locally. Ignored; not automatically hosted. |
| Python environment | `.venv/` | Install separately on each computer. Ignored. |
| Future credentials | `.env` | Currently unnecessary; ignored if introduced. |

`notebooks/` is a placeholder, not a required step. Git transfers code and docs, not ignored downloads, packages, or reports.

## What the tests establish

The current suite has 273 tests across 37 modules. The main checks are listed below; the monthly-import/download and local-intake sections explain their newer checks.

- `test_hmda.py`: shared cohort rules, headers, rows, IDs, and denominator behavior.
- `test_pipeline.py`: preparation and aggregation, exclusions, thresholds, missing locations, and preserving prior outputs after failure.
- `test_boundaries.py`: invented polygons and an injected downloader check geometry, complete responses, and cache integrity.
- `test_join.py`: geographic accounting, unmatched records, and rejection of modified inputs.
- `test_map.py`: rendering, display rules, escaping, and report metadata.
- `test_property_map.py`: bounded source reconciliation, owner-free geometry, missing context and optional Node checks for response order, cancellation, progress/deadlines, zero-valued facts, selected-label/halo lifecycle and location states.
- `test_parcel_cache.py`: restart persistence, cache validation/expiry, shared clients, cooldown, empty/failure retention, bounded transport and failed-write/pruning behavior.
- `test_property_finder.py`: common address forms, exact/grouped IDs, ambiguity, owner-free labels, source invalidation, cache bounds and optional Node checks for nearby browsing/previews.
- `test_property_sources.py`: source contracts, parcel-ID formats, and preservation of address ranges.
- `test_property_download.py`: complete pagination, immutable snapshots, cache integrity, and safe failure on source changes.
- `test_property_lookup.py`: address ambiguity, exact parcel lookup, repeated sales, missing values, escaped output, report provenance, annual isolation, and missing-period failure.
- `test_sales_periods.py`: raw flag adapters, dates, monthly coverage, future anomalies, and failed-refresh preservation.
- `test_history_sources.py`: geographic source identity, coordinate systems, cache integrity, incomplete replies, and ambiguous parcels.
- `test_neighborhood_history.py`: complete/partial/mixed coverage, overlapping sources, nonresidential areas, boundary flags, scoped excerpts, and citations.
- `test_comparison_homes.py`: physical windows, first-exclusion accounting, subject states, historical timing, repeated sales, and ordering independent of valid price magnitudes/assessments/input order.
- `test_comparison_view.py`: readable differences and dates, escaped addresses, distinct unavailable/no-match views, and visibility of source measures and repeated sales.
- `test_comparison_review.py`: independent distance check, multipart centroids, missing/ambiguous/corrupt geometry, source identities, record disagreements, displayed-only scope, and unchanged ranking.
- `test_review_view.py`: unresolved condition/location states, raw-value escaping, distance rounding, evidence checklist, and geometry timestamps.
- `test_evidence_packet.py`: matching frozen report pairs, consistent identities/accounting, subset disclosure, immutable inputs, note schema/context, and unsupported subjects.
- `test_packet_export.py`: exact source copies, ZIP extraction/manifest identities, safe relative links, escaped unverified notes, versioned exports, and preserving older packets on failure.
- `test_notes_validation.py`: mutation-free shared rules, real integer versions/calendar cutoffs, Unicode/date parity with browser validation, partial drafts, controller preservation, transfer failures/races/size boundaries, and the download JSON payload through packet export.
- `test_notes_editor.py`: fixed report/subset context, exact reference copies, safe JSON embedding, draft isolation, old-file preservation, and unsupported subjects.
- `test_local_app.py`: exact search context, immutable builds, source status, file boundaries, real editor/packet bytes, refresh failure, map preparation, saved library, national-rate scope and optional Node checks for notes-preserving report switching.
- `test_browser_fixture.py`: invented checked sources, owner-free geometry, disabled publisher acquisition and temporary report boundaries for optional browser runs.
- `test_app_http.py`: real loopback HTTP from empty installation/search to report/editor/ZIP download, exact manifest/notes bytes and failure preservation.
- `test_serve_cli.py`: documented command startup, missing paths, invalid options and occupied-port handling with an owned subprocess.
- `test_serve.py`: host/origin/body boundaries, routes, errors, query decoding, restricted files and automatic-mode status.
- `test_snapshot_changes.py`: row-total reconciliation, repeated parcels, source identities, explicit versions, corruption and immutable audits.
- `test_mortgage_rates.py`: visible labeled values, dates, changed/ambiguous source rejection, cache integrity and failed refresh.
- `test_update_worker.py`: metadata-only skips, changed/missing source refresh, partial failure, stop/interval rules and advancing future-sale cutoffs.
- `test_retr_history.py`: overlap, unresolved versions, no missing-row deletions, cutoff changes, parcel-order equivalence and immutable history.
- `test_retr_watch.py`: stable completion, restart replay, seed/retention, malformed/changing files, conflicts, bounded work, symlinks, failed publication, corrupt pointers and shutdown.
- `test_retr_import.py`: public XML shape, privacy projection, exact price/date states, multi-parcel scope, duplicates, parser bounds, immutable imports and checksum/path checks.
- `test_conveyances.py`: strict dates, documented precision, future exclusion, unknown codes, reconciled profiles, bounded filters, immutable audits and parcel identity.
- `test_local_mortgage_rates.py`: product/outcome exclusions, missing/exempt/zero rates, weighted-versus-record summaries, inclusive suppression, geographic reconciliation, source changes and immutable caches.

On Windows:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

Install requirements first: some tests import map/download code. Tests do not establish discrimination or model fairness. Browser checks separately covered popups, search, and mobile layout. The reference pipeline and browser checks ran on the development Mac; Windows commands are provided for your computer.

## Three modifications to learn with

### Change the display threshold

```powershell
.\.venv\Scripts\python.exe src\summarize_tracts.py --min-decisions 30
.\.venv\Scripts\python.exe src\join_boundaries.py
.\.venv\Scripts\python.exe src\build_map.py
```

Reopen/reload the report. More tracts should become low count, while county totals remain unchanged. A display rule changes visibility, not cohort membership. Repeat with `20` to restore the default.

### Change text or appearance

Edit a sentence or CSS value in `templates/map_panel.html`, preserve placeholders, and rerun the builder. Check the browser at wide and narrow sizes. This is a useful first edit because it does not alter the denominator.

For polygon colors, read `COLORS` and `style_feature` in `build_map.py`. Keep template legend colors and breakpoints consistent. Rates are proportions: `0.10` means 10%.

### Change which applications count

Read `COHORT_FILTERS`, `COHORT_ID`, and the methods document first. Give a changed cohort its own version, explain the purpose, and update focused tests to express the intended rule. Do not remove checks just to make results pass.

Rerun preparation, summarization, join, and builder. Review exclusions and reconciliation. Preserve the original outputs separately for sensitivity comparisons: a version label alone does not prevent overwriting the default output paths.

## When something fails

| Symptom | First check |
| --- | --- |
| Windows cannot find Python | Use `.\.venv\Scripts\python.exe`, not `.venv/bin/python`. Create the environment with `py -m venv .venv` if absent. |
| Missing CSV | Downloads are ignored. Save the expected raw CSV on this computer using the data notes. |
| Missing dependency | Install requirements with this project's interpreter. |
| Missing header/malformed row | Confirm the expected HMDA download; preserve it and inspect the reported header/line. |
| Audit/checksum mismatch | Rerun the upstream producing step and downstream consumers. Do not edit checksums to bypass validation. |
| Source edit absent from map | Rebuild HTML and reload the correct report. |
| Tiles/libraries missing | Check connectivity and browser errors; the report loads internet resources. |

## Reading and experimenting

Run the unchanged pipeline and find its outputs. Read `hmda.py` and calculate the 22-decision example by hand. Read preparation and aggregation alongside their tests. Learn the ID join before geographic rendering. Then edit a template sentence and rebuild.

For the new property feature, read the field contracts in `property_sources.py`, follow ordered pages through `download_properties.py`, and inspect a local snapshot's audit. Compare its source modification date, retrieval date, and assessment-year counts. Then trace address search to a chosen taxkey in `property_lookup.py` and compare the HTML with its accompanying raw-facts JSON. The [source audit](property-data.md) explains incomplete fields and unmatched sales. To practice a presentation-only change, edit `templates/property_report.html` and rerun lookup for the same parcel.

## Learn the history cards

Start with [the source and method notes](history-data.md), then read `history_sources.py`, `content/history_context.json`, and `neighborhood_history.py` in that order. Geometry answers where a modern parcel overlaps the archived map. Reviewed prose explains what that historical record can support. Each paragraph declares whether its scope is a parcel match, a particular archival area, or Milwaukee as a whole.

Longitude/latitude coordinates are angles. An area calculation in those raw coordinates is not square metres. Pyproj transforms them to local projected coordinates, and Shapely performs established polygon operations there. `always_xy=True` preserves longitude-first input order. An intersection is the shared footprint of two shapes; a union combines overlaps without counting the same land twice. The denominator is the modern parcel's area, not population, loan applications, or the historical area's total size.

Trace three cases by hand in the tests: a completely mapped rectangle, one split across two areas, and one half outside the map. Compare the individual area shares with `covered_share` and `uncovered_share` in a generated report's JSON. A 25-metre flag asks for review near a historical line; it does not measure the archive's positional error. No grade is chosen for unresolved or outside-coverage geometry.

For a small edit, change a card title in the curated JSON and rebuild a parcel report. Keep its citations and scope. To add a new area excerpt, first review the linked archival record, identify its exact area ID/label/grade, write a supported paraphrase with citations, and add it under `area_cards`. The existing D5 entry is an example. Confirm both a matching parcel and an unrelated parcel: the excerpt should appear only where the geographic match supports it. More detailed archival coverage requires curation, not automatic text generation.

## Learn the comparison homes

Read [the comparison method](comparison-method.md), its small JSON rule file, the selection module, and the presentation module in that order. This feature uses two source snapshots with different periods: MPROP characteristics match homes physically, and the explicitly selected annual file supplies recorded sale events. It does not establish what those homes were like when sold or what the subject is worth now. Building area and sale-file finished area remain separate.

`Decimal` preserves boundary checks such as exactly 25% larger. A generator streams the large property table while retaining only keys needed by the sales cohort. A dictionary of lists groups eligible sales by parcel, preserving alternatives. Sorting tuples is lexicographic: compare the first component, then the next only when tied. That makes the ranking deterministic without a learned score or a dollar adjustment.

For example, a 1,130-square-foot home built in 1957 ranks before a 1,129-square-foot home built in 1967 for the 1,130-square-foot, 1972 subject: an exact area match comes first under this declared hierarchy. This is an inspectable project choice, not proof that the first home is the better appraisal comparable. Location, condition, construction style, and renovations remain review gaps.

The reference subject `0730430000` has 777 eligible 2024 sale rows across 759 other parcels; six are displayed. Open the report's selection details to reconcile the 5,690 source rows. Then inspect `comparison_homes` in JSON: every row has an outcome, every eligible parcel has a rank, and repeat sales remain attached to that parcel. The report builder verifies the comparison's source hashes against the snapshot audits.

To experiment, copy `content/comparison_rules.json` to a separate local file. Change the building-area window from `0.25` to `0.10` or the display limit from `6` to `3`, give the experiment a descriptive rule ID, and pass it with `--comparison-rules PATH`. Keep the original unchanged and use `--output-dir reports/comparison-experiment` to preserve the reference report. Check that a display-only change preserves the full candidate pool, while a physical-window change changes eligibility and its recorded exclusions. The supported cohort and ordering require deliberate code/method changes rather than an unsupported settings switch.

Presentation accepts the existing `number_label` function as an argument. Python functions can be passed like other values; this reuses formatting without the presentation module importing the report builder and creating a circular dependency. Text is escaped before HTML insertion, and the complete audit remains in JSON rather than embedding hundreds of candidate records into the visible page.

Use a small experiment branch, for example `git switch -c codex/try-map-colors`. Review `git diff` and `git status`, commit understood changes with short lowercase messages, and push after two or three commits. You can make useful changes before learning every dependency's internals.

## Learn the newer sales layer

Read [newer-sales notes](newer-sales.md), `property_sources.py`, and `sales_periods.py` first. The source contract changes by year: 2024 uses `SoldAsVacantLand` (`N`/`Y`), while 2025/2026 use `SoldasVacantFlag` (`0`/`1`). Python treats the nonempty string `"0"` as true, so ordinary truthiness would interpret this incorrectly. An explicit dictionary maps codes to a common meaning, preserving raw columns and treating unrecognized codes as unknown.

Then trace `--sales-year` through `property_lookup.main`, `build_report`, the exact snapshot name, annual rule file, `build_comparisons`, the template, and output filename. There is no pooling or cached-year fallback. The 2024 report keeps its original filename; newer reports append `_sales_2025` or `_sales_2026`. Custom comparison rules must declare the selected year.

`profile_sales` describes the entire raw file rather than only the subject or eligible comparisons. Its monthly counts include future anomalies, while `latest_nonfuture_sale_date` distinguishes usable chronology from the raw maximum. In the reference 2026 file, December 30 is future relative to December 23 retrieval; October 25 is the latest nonfuture date. The raw row and anomaly identity remain auditable. Reported events and eligible comparisons use the frozen retrieval cutoff. This does not infer another date or promise completeness through October 25.

Try a synthetic future event in the tests and confirm it remains in the profile but disappears from accepted events/eligible comparisons. Then select 2025 and verify the source key, rules, headings, and filename all change together. The reference subject has 755 eligible other parcels in 2025 and 575 in 2026, with six displayed per period; the original 2024 result remains 759.

Report JSON now declares `format_version: 2`, uses a generic `sales` event list plus `sales_period`, and retains the actual annual key under `sources`. When writing a consumer, check the version and reporting year first. `sales_period.future_dated_rows` is source-wide, so an entry there need not be a candidate or belong to the subject. Each comparison row still receives only its first outcome; another earlier exclusion can explain a future row's comparison outcome.

## Learn the location and condition layer

Read [the source contract](location-condition.md), `comparison_review.py`, `prepare_comparison_locations.py`, and `review_view.py`. The geometry preparation command first reproduces the chosen year's physical comparisons, then obtains only the subject and displayed parcel polygons. It does not download every candidate in the full pool. Rebuilding the report reads these checked local caches and records the versions used.

Longitude and latitude are angles, not meters. `Transformer` projects each complete parcel into local EPSG:26916 coordinates; Shapely calculates the polygon centroid; `math.dist` measures Euclidean separation. The coordinates and conversion constant are retained in JSON. A multipart/concave centroid may lie outside its polygon and is not a house location. The app labels this an approximate parcel-center distance and makes no route/amenity or neighborhood-quality inference. An independent geodesic test checks a synthetic north/south separation.

`record_checks` preserves raw year/unit/bedroom/bath values and separately parses finite whole numbers. Each pair either agrees, differs, or lacks comparable inputs. It never equates building area with sale-file finished area. Example: the reference third ranked 2026 comparison has two full baths in the sale file and one in current MPROP. A correction, definition, timing difference, or physical change could explain that; the code does not choose an explanation. Condition remains unestablished even when all five values agree.

The report's additive `comparison_review` object contains displayed candidates only. `comparison_homes` still contains the complete ranked pool. Both record the same input hashes and selected year. Review construction leaves the selection object untouched, so geometry preparation cannot change the chosen homes or their physical order. Missing geometry yields an unavailable distance; a corrupt prepared snapshot stops the rebuild before replacing the previous report.

To practice, use a temporary geometry directory and rebuild with `--history-dir PATH`: unavailable location should remain distinct from a measured zero distance. Run preparation with that same directory, then rebuild and inspect the source dates/checksums. Change a synthetic sale bedroom count in a test and inspect the recorded disagreement without introducing a condition score. To add actual condition evidence later, design attributable observation dates and source references first; the current printable checklist does not save observations.

## Learn the evidence export

Read [packet instructions](evidence-packet.md), then `evidence_packet.py`, `packet_view.py`, the packet template, and `build_evidence_packet.py`. This branch starts with an already generated report rather than raw city data. Exporting is a frozen copy: it does not download new sources, pick a different year, or rerank candidates.

`read_bytes` captures the original HTML/JSON. Their checksum pair, selected year, source identities, comparison accounting and review references must agree. `select_comparisons` restricts optional choices to the displayed set and filters in original physical order; omitted keys remain visible. `packet_data` uses `deepcopy` so packet-specific organization cannot mutate the source audit. Questions use packet wording for supplied notes while the original report's bytes remain unchanged.

Optional notes are a separate schema with observation date, time context, reference and parcel. The code checks their structure and dates, not whether their claims are true. HTML escaping makes supplied statements/references text, never executable page code. Source citations accept HTTP/HTTPS only. Notes do not update property records or resolve condition. The packet includes their original bytes when explicitly supplied.

`build_packet` creates files in temporary staging. A manifest records byte counts/checksums, and `ZipFile` bundles exact original supporting files plus the rendered summary and instructions. Archive members are read back and reconciled before one complete directory is renamed into place. The manifest and ZIP cannot include their own file identities without a circular dependency, so the manifest explicitly excludes both. Checksums identify files; they do not prove publisher authenticity.

To practice, export all displayed comparisons, then request just the third using `--comparison-taxkey`. Its physical rank should still be three and all omissions should be listed. Extract the ZIP into another directory and open `packet.html`: relative links should reach the unchanged original report/audit. Try a synthetic note with a future date or another parcel ID and confirm export fails without replacing old packets. Read the valid-notes tests before supplying real observations. No PDF library is involved; the browser's print controls produce a PDF when requested locally.

### Follow the report and packet presentation

`templates/property_report.html` and `templates/evidence_packet.html` are the self-contained reading layouts. They contain their own styles, section indexes and print rules. A new report uses the current property template; a packet uses the current packet template while keeping the exact original report/audit beside its summary. Editing a template does not change a previously frozen output.

For a comparison, trace `render_candidate` into `render_candidate_review`, then find `render_disclosure` in `report_sections.py`. The callers escape source strings while building one body of HTML. The helper reuses that body for a screen disclosure and a plain print section. The property template shows only the screen version during normal reading and the print version when printing. This deliberate second presentation keeps repeat-sale rows, selection accounting and record checks available without asking the reader to open every disclosure. It adds no browser script or new calculation, and it preserves the reader's expanded/collapsed state.

In the packet, `render_packet_comparison` pairs each of six physical facts with its signed difference in a definition list (`dl`, with `dt` labels and `dd` values). Zero still means a recorded match; unknown condition remains explicit. Prices, dates, parcel IDs and original physical ranks retain their source context. To practice, change a comparison label or spacing in a template, build into a separate output folder, and compare the audit's candidate values and ranks before and after. Use the source/audit files to check the evidence and the browser to check navigation, narrow layouts and printing.

## Learn the browser notes editor

Read [the editor guide](notes-editor.md), the shared schema and `validate_notes` in `evidence_packet.py`, `build_notes_editor.py`, the template, then its JavaScript. Python checks the source report and produces one self-contained HTML page with fixed subject/year and an allowed parcel list. JSON inside an inert script block is escaped against closing-tag breakout; the page parses it as data. The source report/audit remain byte-identical adjacent files.

The browser uses its own in-memory notes object. `textContent`, input `.value`, and created DOM nodes display text without treating references/statements as HTML. Input event listeners update this object; add/remove actions rerender groups with stable indexed labels. JSON import is asynchronous, so request tickets prevent an older read from replacing a more recent file choice. Pending replacements leave current text intact until the user chooses what to do.

Strict browser validation mirrors the Python schema, including Unicode character lengths and whitespace. Draft validation intentionally allows unfinished fields, while keeping structure/context and size bounded. `localStorage` is touched only by explicit draft actions; exceptions preserve the form. Draft identity includes the frozen report's JSON bytes and selected parcel order. Download uses a Blob and a temporary object URL, then revokes that URL. The UI says a download was requested, because JavaScript cannot prove that a browser save step completed.

A dirty fingerprint tracks notes relative to the last initial/imported/browser-draft copy. Unkept edits trigger an unload warning. A download request leaves this fingerprint unchanged, since the browser may cancel or fail to save. The warning remains active even after a successful download; explicitly save a browser draft or import the saved JSON to establish a matching kept copy. Download setup failures preserve text and clean up the temporary URL/link.

File reads also snapshot the starting form. If newer edits are saved as a draft before a read finishes, the changed fingerprint still forces a replacement choice. Restoring or applying a replacement invalidates earlier read tickets. This matters because checking only whether a form is dirty at completion would miss newer work that has already been saved.

### Follow the polished writing form

The editor's section index leads through purpose, observations, questions, keeping work and imports. The import tools sit after the writing area, with a direct shortcut near the introduction. `notes_editor.html` keeps subject/year/reference links visible and separates a portable JSON download from an optional browser draft. Build a new editor to use this template; older generated editors keep their embedded layout and script.

`field` connects each generated input to its label, hint and count using `aria-describedby`. Observation metadata is grouped together, while reference and statement fields have room for longer text. The empty-state messages explain that observations and questions may be omitted; an added row still needs its required fields before download. `updateCount` calls `trimNotesText` and `textLength`, matching the validator's whitespace and Unicode rules. An emoji counts as one code point. Counts flag over-limit text without truncating it or adding a native `maxlength` to the notes fields, so unfinished drafts remain editable. Input listeners update the count without rebuilding the field and moving the cursor.

The keeping-work message distinguishes the starting notes, an imported copy, a saved browser draft and later unconfirmed edits. Those labels describe which copy matches the form; they do not certify a browser download. The replacement choice still focuses `Keep editing` first. Keeping the current work or accepting a replacement then returns focus to the purpose field, rather than leaving it on a button that has become hidden. Async read tickets, draft validation, download bytes and source-record boundaries continue through their existing checks.

### Browser function inventory

| File | Function or method | Responsibility |
| --- | --- | --- |
| `notes_editor.js` | `utcToday` | Supply the current UTC calendar cutoff for browser validation. |
| `notes_editor.js` | `textLength` | Count Unicode code points, matching Python string lengths. |
| `notes_editor.js` | `trimNotesText` | Use the shared Python trimming characters before checking text limits. |
| `notes_editor.js` | `hasExactFields` | Require object fields that match the notes schema. |
| `notes_editor.js` | `validCalendarDate` | Reject malformed, impossible and future dates for a supplied cutoff. |
| `notes_editor.js` | `validateNotes` | Check packet-ready notes against fixed subject/year/parcel choices. |
| `notes_editor.js` | `validateDraft` | Keep unfinished work within a valid context and bounded document structure. |
| `notes_editor.js` | `NotesEditor.constructor` | Initialize state, controls, draft availability and the unload warning. |
| `notes_editor.js` | `NotesEditor.isDirty` | Compare current notes with the initial/imported/browser-draft fingerprint. |
| `notes_editor.js` | `NotesEditor.say` | Announce an action result as text. |
| `notes_editor.js` | `NotesEditor.changed` | Clear stale errors, describe the current kept-copy state and update the purpose count. |
| `notes_editor.js` | `NotesEditor.showErrors` | Render readable validation errors and focus them. |
| `notes_editor.js` | `NotesEditor.bindActions` | Connect controls to explicit form/import/download/draft actions. |
| `notes_editor.js` | `NotesEditor.updateCount` | Count trimmed Unicode characters, show the limit and mark over-limit text without changing it. |
| `notes_editor.js` | `NotesEditor.field` | Create a labeled input, associated guidance/counts and an input listener that preserves the current field. |
| `notes_editor.js` | `NotesEditor.render` | Rebuild grouped observations/questions, optional empty states, labeled fields and list-limit buttons. |
| `notes_editor.js` | `NotesEditor.downloadNotes` | Request validated notes JSON, retain the edit warning, and clean up on success/failure. |
| `notes_editor.js` | `NotesEditor.importPasted` | Send explicit pasted UTF-8 JSON through the same bounded guarded import. |
| `notes_editor.js` | `NotesEditor.importNotes` | Read a bounded file, reject stale reads, and protect edits made during the read. |
| `notes_editor.js` | `NotesEditor.proposeReplacement` | Ask before replacing unkept edits or work changed during a read. |
| `notes_editor.js` | `NotesEditor.applyReplacement` | Load an approved import/draft, invalidate older reads and return keyboard focus to the purpose. |
| `notes_editor.js` | `NotesEditor.refreshDraftButtons` | Check scoped draft availability and handle unavailable browser storage. |
| `notes_editor.js` | `NotesEditor.saveDraft` | Save an explicit unfinished browser copy or retain current text on failure. |
| `notes_editor.js` | `NotesEditor.restoreDraft` | Invalidate older reads, check the stored envelope/context, and propose a replacement. |
| `notes_editor.js` | `NotesEditor.deleteDraft` | Remove only this browser draft while preserving the current form. |

Four `.cjs` test drivers exercise notes validation, controller transfers and rendered fields. The existing controller/transfer drivers share DOM/storage/download doubles in `notes_controller_fixture.cjs`; `check_notes_layout.cjs` uses a separate richer invented page to run the actual editor constructor and rendering. Five optional Node-backed notes-editor methods invoke those four drivers. Two further optional methods use `check_app_notes.cjs` for app file/text transport and `check_app_workflow.cjs` for report switching and chapter navigation. Tests cover invalid import preservation, pending replacements, failed storage, draft deletion, delayed reads, download setup cleanup, and the Blob's JSON through the Python packet exporter. Actual browser checks covered form edits, partial drafts, validation, download-request messaging, and the narrow layout. A saved Chrome download also passed through packet export on December 25. Those December 25 file-picker attempts stalled. The later [native Windows run](native-windows-dialogs.md) now verifies actual Open/Save controls in both headed browsers; [the transfer checks](notes-transfer-checks.md) preserve the dated record and a manual repeat procedure.

In the JavaScript class, `this` means one editor instance with its own notes/context. Arrow callbacks keep that same `this` while responding to input and button events. `async`/`await` lets file reading finish without freezing the form; a request counter guards the order of completions. `JSON.parse` reads data and `JSON.stringify` creates the portable notes format. Neither runs text as code. The standalone notes editor cannot invoke Python. Downloaded notes can be supplied to the packet CLI or selected in the local app, whose explicit request calls the same authoritative exporter. The local app transfers original file bytes to its local server; it sends no notes to an outside publisher.

## Learn the complete local app

Run `src/serve.py`, open its loopback address, then read `templates/app.html`, `app.css`, `app.js`, `local_app.py`, and the server handler. The app has no second version of the comparison rules: it calls the existing builders. [The app guide](local-app.md) gives the exact Windows/Mac commands and file locations.

```mermaid
flowchart TD
    UI[Browser address workspace] --> HTTP[serve.py: bounded same-origin requests]
    HTTP --> APP[LocalApp: validate context and paths]
    APP --> SEARCH[Verified local address search]
    APP --> REPORT[Existing property report builder]
    APP --> GEO[Official historical and parcel preparation]
    APP --> EDITOR[Existing offline notes editor builder]
    APP --> PACKET[Existing exact-byte packet exporter]
    APP --> REFRESH[Verified source downloads and snapshot comparisons]
    APP --> RATE[Dated national PMMS snapshot]
    WORKER[Optional UpdateWorker] --> REFRESH
    WORKER --> RATE
    REPORT --> FILES[Versioned reports/app files]
    EDITOR --> FILES
    PACKET --> FILES
    REFRESH --> FILES
    FILES --> UI
```

A Python **class** groups state and methods for one object. `LocalApp(...)` constructs one service; `self` is that instance, with its report/data paths. `__init__` initializes it. `AppServer` and `AppHandler` inherit standard-library HTTP behavior and override specific methods. GET reads status/search/files; POST explicitly creates or refreshes outputs. JSON is the request/response format, and the original uploaded notes bytes are base64-encoded for transport before authoritative validation. This encoding is not encryption and does not verify a claim.

A `Lock` serializes builds/refreshes so two requests do not publish competing app operations at once. The server can still accept browser connections while a build is working. The optional worker uses an `Event` to stop its wait on shutdown. It checks publisher timestamps, records failures separately, and retains old evidence. It runs only with the local process; there is no OS task or Codex reminder behind it.

The complete source inventory is 157 top-level Python functions plus the following 55 Python class methods. Notes-editor browser functions are inventoried above; the app helpers follow below.

| File | Method | Responsibility |
| --- | --- | --- |
| `parcel_cache.py` | `ParcelViewCache.__init__` | Own bounded storage, worker state, clock and cooldown. |
| `parcel_cache.py` | `ParcelViewCache._read` | Ignore broken/expired caches and recheck disk entries before reuse. |
| `parcel_cache.py` | `ParcelViewCache._covering` | Find the most recently checked enclosing window without merging partial coverage. |
| `parcel_cache.py` | `ParcelViewCache._save` | Make room, then atomically replace only a complete owned cache file. |
| `parcel_cache.py` | `ParcelViewCache._reply` | Copy saved data and add current progress/date/cooldown without mutating it. |
| `parcel_cache.py` | `ParcelViewCache._run` | Validate and publish a nonempty result; retain old data on empty/failure. |
| `parcel_cache.py` | `ParcelViewCache.view` | Immediately return recent/saved/progress states and share one background job. |
| `local_app.py` | `LocalApp.__init__` | Store resolved output and explicit data locations. |
| `local_app.py` | `LocalApp.url` | Encode a generated file's relative browser URL. |
| `local_app.py` | `LocalApp.file_path` | Restrict reads to regular app outputs without traversal/symlink escapes. |
| `local_app.py` | `LocalApp.data_status` | Expose verified ready/missing/corrupt source coverage. |
| `local_app.py` | `LocalApp.state_prices` | Read selected manual state prices with declaration, whole-return scope and restricted audit link. |
| `local_app.py` | `LocalApp.transfer_watch` | Read a bounded verified transfer view with separate source/retrieval times and cache age. |
| `local_app.py` | `LocalApp.search` | Return bounded ambiguous address matches with retrieval time. |
| `local_app.py` | `LocalApp.map_layers` | Offer checked optional context with explicit missing states. |
| `local_app.py` | `LocalApp.map_view` | Browse a bounded city parcel window without building evidence. |
| `property_finder.py` | `PropertyLabelCache.__init__` | Own one lock, source identity and bounded in-memory label cache. |
| `property_finder.py` | `PropertyLabelCache.labels` | Stage selected labels, recheck source identity and retain at most 2,000 entries with copy isolation. |
| `local_app.py` | `LocalApp.map_labels` | Return owner-free labels from a checked city snapshot with independent source/retrieval dates. |
| `local_app.py` | `LocalApp.map_property` | Read exact checked property facts, cached geometry and sourced history. |
| `local_app.py` | `LocalApp.map_report` | Read the frozen report facts/comparisons for the adjacent panel. |
| `local_app.py` | `LocalApp.create_report` | Publish a new complete frozen report pair. |
| `local_app.py` | `LocalApp.checked_report` | Require a validated original app report pair. |
| `local_app.py` | `LocalApp.requested` | Check the optional subset's shape before shared selection. |
| `local_app.py` | `LocalApp.create_editor` | Build the existing editor for exactly that frozen context. |
| `local_app.py` | `LocalApp.create_packet` | Validate optional file bytes and export a new packet. |
| `local_app.py` | `LocalApp.refresh` | Acquire one supported source and save its revision audit. |
| `local_app.py` | `LocalApp.rates_status` | Show dated national context and staleness without local-quote inference. |
| `local_app.py` | `LocalApp.refresh_rates` | Explicitly retrieve the official national benchmark without borrower data. |
| `local_app.py` | `LocalApp.prepare_context` | Check source hashes, prepare exact geography, and build a separate report. |
| `local_app.py` | `LocalApp.describe_report` | Give reopened/new reports the same browser context. |
| `local_app.py` | `LocalApp.library` | Verify and offer the ten most recent frozen report pairs. |
| `local_app.py` | `LocalApp.local_rates_status` | Expose verified historical aggregates and an exact audit copy, or missing/stale states. |
| `local_app.py` | `LocalApp.build_historical_rates` | Build the fixed 2024 product from local raw data without a publisher request. |
| `serve.py` | `AppServer.server_bind` | Use exclusive Windows port ownership before the standard bind, with port sharing disabled. |
| `serve.py` | `AppServer.__init__` | Bind loopback, hold the service, and initialize build/update state. |
| `serve.py` | `AppHandler.allowed_host` | Limit requests to the expected local host/port. |
| `serve.py` | `AppHandler.send_bytes` | Return typed bytes and bounded-response metadata. |
| `serve.py` | `AppHandler.send_json` | Serialize an explicit JSON result/error. |
| `serve.py` | `AppHandler.do_GET` | Route reads without exposing raw datasets or arbitrary files. |
| `serve.py` | `AppHandler.do_POST` | Check origin/body limits and serialize explicit mutations. |
| `mortgage_rates.py` | `PageText.__init__` | Initialize source-text collection. |
| `mortgage_rates.py` | `PageText.handle_starttag` | Enter script/style exclusions. |
| `mortgage_rates.py` | `PageText.handle_endtag` | Leave excluded script/style content. |
| `mortgage_rates.py` | `PageText.handle_data` | Collect only the remaining source text. |
| `import_retr_monthly.py` | `BoundedReader.__init__` | Initialize exact-byte hashing, incremental UTF-8 checking and stream limits. |
| `import_retr_monthly.py` | `BoundedReader.read` | Read bounded chunks, reject oversized/invalid input and expose completed-byte identity. |
| `watch_retr.py` | `StatePriceWorker.__init__` | Configure one inbox, shared lock, bounded interval and local-only status. |
| `watch_retr.py` | `StatePriceWorker.run_once` | Serialize intake and expose top-level failures without stale publication flags. |
| `watch_retr.py` | `StatePriceWorker.scan` | Seed checked imports, detect stable reports, limit work, accumulate history and report per-file states. |
| `watch_retr.py` | `StatePriceWorker.run` | Repeat local checks independently of daily publishers with interruptible shutdown. |
| `update_worker.py` | `UpdateWorker.__init__` | Bound the interval and initialize stop/status state. |
| `update_worker.py` | `UpdateWorker.check_dataset` | Compare catalog timing and refresh missing/changed or cutoff-matured data. |
| `update_worker.py` | `UpdateWorker.run_once` | Check sources independently and report partial failures. |
| `update_worker.py` | `UpdateWorker.run` | Repeat checks with an interruptible wait while the app runs. |

| Browser file | Helper | Responsibility |
| --- | --- | --- |
| `app.js` | `ui` | Find one owned element by its ID. |
| `app.js` | `announce` | Show accessible readable action status/errors. |
| `app.js` | `request` | Send/receive local JSON and surface unsuccessful responses. |
| `app.js` | `work` | Keep one active UI action, including a stable notes textarea, and restore controls afterward. |
| `app.js` | `link` | Create only generated-app output links. |
| `app.js` | `paragraph` | Insert supplied strings as text instead of markup. |
| `app.js` | `showData` | Display checked sources, benchmark, worker state and saved reports. |
| `app.js` | `showPriceIntake` | Display local intake progress/errors and read changed history without querying DOR. |
| `app.js` | `showStatePrices` | Render whole-return prices, both dates, complete parcel scope and review flags; guard stale reads. |
| `app.js` | `showTransfers` | Render checked transfer months, raw codes, counts and missing/corrupt/stale states. |
| `app.js` | `renderLocalRates` | Filter reported tract IDs and display counts without exposing suppressed estimates. |
| `app.js` | `updateChapter` | Mark the visible workspace chapter without moving keyboard focus. |
| `app.js` | `displayReport` | Open a frozen context, preserve same-report inputs, or keep a proposed switch pending while notes are present. |
| `app.js` | `resolveReportSwitch` | Keep the current report and notes, or explicitly switch and clear temporary notes inputs. |
| `app.js` | `buildReport` | Request a new selected-year parcel report. |
| `app.js` | `openMapProperty` | Guard notes before exact selection, preserve failed loads and connect checked facts to the map. |
| `app.js` | `showNotesSelection` | Identify the explicit optional notes file and byte count. |
| `app.js` | `notesSource` | Choose file or pasted text; reject conflicting inputs and keep file bytes distinct. |
| `app.js` | `notesBytes` | Bound and encode original file bytes for exact preservation. |

The app's event listeners connect search choices, map preparation, editor/packet generation, selected-file clearing, refreshes and local polling. The named app helpers total nineteen. The main map adds four helpers (`mapCitation`, `requestParcelView`, `containsMapView`, `parcelFingerprint`) and twenty-one `PropertyMap` methods, inventoried below. The property picker adds three helpers and thirteen methods, inventoried in the discovery section below. Notes retain seven helpers/eighteen methods, and the separate lending map retains two helpers. Inline callbacks serve their containing action rather than defining separate data rules.

For a practical modification, change the app's introductory copy in `app.html`, reload, then review the diff. To trace behavior, start at the `Build evidence packet` listener, follow its POST into `AppHandler.do_POST`, `LocalApp.create_packet`, and `build_packet`, then inspect the ZIP manifest. To study updates, compare two snapshot IDs with `snapshot_changes.py`: additions, removals and revisions partition source rows, while event dates keep their original meaning. Do not relabel an API row insertion as a confirmed sale today.

The national benchmark's source date is the PMMS publication date, not a per-neighborhood observation. The parser fails if labels are missing/ambiguous or dates/values are invalid. The original HTML is retained without executing it. A trained sales-price model and a finding of fair value remain different future questions; see [release status](release-status.md).


The paste path is explicit: typing JSON does not replace form notes. `importPasted` builds a UTF-8 Blob, then reuses `importNotes`, its async ticket and its replacement choice. For packets, `notesSource` accepts one source only, and `notesBytes` encodes that source without reserializing its JSON. A selected file retains original bytes; pasted text is a new UTF-8 copy. The app script exports these transport helpers and the report-switch/navigation helpers under Node without attaching page startup actions. `check_app_notes.cjs` verifies both paths and the Python test carries their exact bytes through packet export. The browser inventory has nineteen app helpers, seven notes-editor helpers and eighteen notes-editor methods. The main map and property picker have their own complete inventories below.


### Follow the current report workspace

The report workspace sits directly after search. Search results expand when a response arrives and fold when a report actually opens. `displayReport` focuses the report heading, reveals the current-report chapter link and keeps the same report's notes/results when it is reopened. A different report with selected or pasted notes goes into `pendingReport`: the visible report stays unchanged until `resolveReportSwitch` receives a choice. Keeping the current report drops that pending selection; confirming opens it and clears the temporary inputs. Saved files remain separate. A new report may already have been built before the display choice, so canceling a switch does not undo that saved build.

Trace the search listener to see why it clears old results before awaiting a response: a failed request should leave no previous parcel list presented as the new search. Read `work` to see how the textarea joins other disabled controls while an action runs. `updateChapter` uses the visible section positions to set `aria-current="location"`; its scroll listener batches updates into animation frames and does not take focus. The named table regions in `app.html` can receive keyboard focus for horizontal scrolling. `check_app_workflow.cjs` exercises the preservation and navigation behavior with invented page elements; visual layout is checked separately in a real browser.


## Learn the historical local-rate branch

`local_mortgage_rates.py` reads the existing raw HMDA CSV and reuses `is_cohort_member`. It then applies an explicit narrower origination/product filter, classifies rate values, and collects only aggregate lists/counters by reported tract. Decimal arithmetic keeps percentages such as 6.875 in percentage units; it does not turn them into 0.06875 or an APR. Means are per record, not loan-balance weighted. Median sorts the group's numeric rates. Below the display minimum, both results remain null, including in JSON.

First exclusions partition source rows; county product/reporting counts reconcile to tract plus unlocated counts. A checksum before/after reading catches source changes during work. Immutable derived versions retain their source hash and product definition. `LocalApp.local_rates_status` refuses stale summaries and exposes an exact aggregate audit copy only when it matches the checked cache. The browser renders those aggregates through text nodes, not individual application records. National current-week PMMS and historical 2024 tract estimates stay visibly separate.

To practice, run `src/local_mortgage_rates.py --minimum 10 --output-dir data/processed/rate-experiment-10` and compare with a separate minimum-30 output. Differences in display coverage are not changes to the underlying loans or evidence of discrimination. Read [the historical-rate method](historical-local-rates.md) before changing product flags or interpreting geographic differences.


## Learn the daily transfer branch

The new `conveyances` dataset selects different fields from the same MPROP resource without changing the old property-facts contract. That separation matters because a frozen report must continue to verify against its original exact columns. `download_properties.py` still owns acquisition and atomic publication. Before publishing a transfer snapshot, it calls `profile_conveyances`; loading recomputes that profile from checksum-verified CSV and its original retrieval cutoff. An edited profile cannot silently rewrite coverage.

`conveyance_date` returns both a parsed date and a named state. Missing, unsupported and future dates are distinct from accepted dates. The city dictionary documents month precision despite the API's full strings, so `watch_rows` sorts by month and parcel, without implying within-month event order. `Counter` gathers counts without losing raw records. A `set` detects duplicate parcel keys; the function raises an error instead of allowing a dictionary assignment to overwrite an earlier observation. Unknown method codes stay raw, and no code alone is treated as proof of a market sale.

Trace the filter form into `showTransfers`, `/api/transfers`, `LocalApp.transfer_watch`, `load_snapshot`, and `watch_rows`. This path reads local data only. The refresh button instead calls the existing same-origin POST route, downloads a new immutable acquisition and saves a full source-change audit. First acquisition means baseline; later revisions can be corrections. The optional worker checks this source separately and advances a future-date cutoff through a new acquisition, never by mutating old evidence.

To practice, use invented rows in `test_conveyances.py` to add a missing date or unsupported code and predict the profile before running the tests. Compare an address filter with an exact parcel filter. Do not turn a changed date/type into a sale alert or derive price from a transfer fee. Read [the source contract and real reference result](live-transfers.md). At this branch's original checkpoint, the inventory covered 134 top-level Python functions, 38 Python class methods and sixteen app helpers; the current inventory above includes later additions.


## Learn the public state-price import

The source research found a supported XML report in DOR's public search. That is a different interface from its credentialed vendor web services. We downloaded actual reports and the public export XSD, checked raw names/date formats and matched a city record by legal reference. The same price had conflicting city/state dates, demonstrating why source names and date meanings must travel with the number. Read [the findings](sale-price-sources.md) before changing comparison rules.

`import_retr.py` uses ElementTree only for bounded UTF-8 input. It rejects DTD/entity declarations, checks the observed namespace/root, requires exactly one selected leaf and keeps complete parcel lists. The selected structure is checked rather than claiming full XSD validation. No remote XML schema is loaded. Fields unrelated to the price/source question are not copied; source party names and mailing/financing fields never enter the selected snapshot.

A state price belongs to a return, with a nested list of parcels. This differs from the annual file's row structure: duplicating a whole amount for every parcel would invent prices. `source_amount` returns an exact Decimal-derived string plus a named state; a zero is preserved and estimated value never fills a blank price. `source_date` keeps raw/source-calendar values at a frozen import cutoff. County/document groups and taxkeys are strings, preserving leading zeroes. Repeated groups fail for review because the export does not establish amendment/version identity. Source methods and the limited review flags never certify a market sale.

`import_export` reads the original file once and records those bytes' hash, then atomically publishes owner-free selected JSON and its checksum pointer. Import time is not a network retrieval timestamp. The importer-declared selection may be one record rather than the whole city. Earlier snapshots remain intact, and importing another file changes the current selection without silently merging or turning revisions into alerts.

Trace the app form through `showStatePrices`, `/api/state-prices`, `LocalApp.state_prices`, `load_import` and `select_records`. It reads local data only. Its request ticket discards an older response after a newer read/filter; strings enter text nodes. No browser query can import an arbitrary file or invoke the state site. The optional publisher worker is unchanged. The full selected audit is served only inside generated app outputs.

For practice, add a second invented parcel to a return in the test fixture. Predict the whole-return amount and multi-parcel flag before running tests; no allocation should appear on the parcels. Then blank the reported price and confirm estimated value stays separate. Use separate output folders when experimenting with actual manually downloaded XML. At this branch's original checkpoint, the inventory was 134 top-level Python functions, 38 Python class methods and sixteen app helpers; the current inventory above includes later additions.


## Learn automatic local price intake

`StatePriceWorker` is a second background worker, sharing the app build lock with the daily publisher worker but keeping its own shorter interval. Its source is one explicitly configured local folder. A regular report file must have the same identity/size/modification-time fingerprint in two checks, and those attributes are verified again while bounded bytes are read. Partial-download names and unrelated XML are not inputs. A file hash identifies exact bytes; it does not certify the truth of the source. Repeated unchanged files use an in-memory cache, while saved source hashes prevent replay after restart.

The history separates a source reference from an observed content variant. County/document groups retain every selected version, with source hashes and first-observed local times. An omitted group in a partial export stays present. Different prices/dates under one reference remain unresolved; a newer filename, modification time or recording date does not choose a winner. Parcel order and derived date-status labels are excluded from content identity so harmless reorderings or cutoff advancement do not invent an amendment. All whole-return/parcel-scope safeguards remain intact.

`merge_observations` builds a new value from a deep copy, leaving the previous history unchanged. `save_history` stages a complete JSON and atomically publishes a checksum pointer. Top-level errors retain old history and clear the current check's published/change flags. Per-file failures remain visible while other valid files proceed. Missing saved-history pointers stop extension rather than silently resetting the accumulated data. Public XML has no authenticated amendment ledger, so these are observations rather than transaction corrections.

The app prefers checked history after it exists. `showPriceIntake` polls local status every five seconds and calls `showStatePrices` only for a new checked history or a history error. It does not poll the state's website. The query ticket protects newer filter choices, and intake polling is guarded against overlapping requests. Frequent clock changes are plain text, avoiding repeated screen-reader live announcements.

To practice, use a separate temporary inbox/output folder and the invented XML fixture. Add an overlapping export and predict new group/variant counts, then add a conflicting amount and confirm both remain visible. Delete only a disposable test input and verify saved observations remain. Never test invented values in the real download inbox/history. [The automatic-intake guide](automatic-prices.md) explains Windows startup and the unresolved remote acquisition requirement. At this branch's original checkpoint, the inventory was 134 top-level Python functions, 38 class methods and sixteen app helpers; the current inventory above includes later additions.

## Learn the remote-download boundary

An API that retrieves a known record does not necessarily discover new records. DOR's inspected retrieval examples need a receipt or county/document identifier. A timer cannot turn those inputs into a complete list of newly recorded sales. [The download investigation](dor-downloads.md) records this distinction, the separate approval requirement and the difference between service XML and public-export XML.

A namespace identifies a vocabulary; it does not prove the expected root, nesting or field names. The current public importer correctly requires its observed structure. A future approved retrieval client needs a separately verified adapter instead of renaming a service response to match the watcher's filename pattern. Likewise, a successful local file import proves processing, not a successful remote download. No functions, dependencies or environment variables were added during this documentation-only investigation.

## Learn streaming monthly imports

The approved historical-page inspection established a different public acquisition route: one statewide XML per selected month. A real November export exceeded the ordinary importer's 20 MiB bound. `import_retr_monthly.py` therefore reads bounded chunks and releases each XML return after checking it, rather than raising the small-report limit and building a statewide tree in memory. The hardened parser refuses document types, entities and external references; UTF-8, depth, element, file and in-progress return limits bound the work further.

Every return passes the shared selected-field checks before the city filter is applied. Every recording date must match the explicitly requested completed month. Conveyance dates retain their independent values and accepted/missing/invalid/future states. A selected city return keeps its entire parcel list, including out-of-city parcels. The price is not divided or duplicated. The real source XSD allows missing property use, so the shared importer now preserves that unknown with a review flag instead of rejecting it.

The reader's digest identifies the entire original statewide file, while its audit counts reconcile discarded and selected records. The selected JSON contains no party or mailing fields. Publication happens only after complete XML, valid scope and unchanged file identity; a malformed tail cannot replace good data. `save_import` shares the existing immutable publication code across both commands. Practice with the invented monthly fixture and separate temporary output: change the last recording date or truncate the closing tags, then confirm the previous pointer is unchanged. The current source inventory is 139 top-level Python functions and 40 class methods; browser helper counts are unchanged.

## Learn the optional monthly download helper

`download_retr_monthly.py` separates an operator decision from repeatable browser actions. It opens the public historical tool and waits for its heading after the person using it has decided whether to accept DOR's agreement. There is no Agree click, stored consent, session replay or vendor credential. It then scopes the month link to the selected year's group, verifies XML is checked and uses the browser's download object rather than inventing a file URL.

The asynchronous `download_month` function waits for a bounded download, verifies its filename and runs the full streaming validation before retaining an immutable local raw archive. An acquisition audit keeps exact hash/size and actual request/completion times, separately from source dates. The city import rechecks the archived file before publishing. Failed staging is cleaned up; a valid archive survives a later publication failure. The optional requirements file adds Playwright; the normal app needs no browser dependency. Fake-browser tests exercise file/publication failures without accepting an agreement. They do not establish a real end-to-end run of this optional command. The complete current inventory is listed above: 157 top-level Python functions (including async functions), 55 class methods and nineteen app helpers, alongside seven notes-editor helpers and eighteen notes-editor methods.


## Lending map presentation helpers

| File | Helper | Responsibility |
| --- | --- | --- |
| `lending_map.js` | `filterTracts` | Filter existing tract rows, announce matches and show the empty-search state. |
| `lending_map.js` | `initializeLendingMap` | Keep filtering independent of map libraries, mount the existing map and restore its audited county bounds. |

These two lending-map helpers join the existing app/notes inventory; Python functions and methods are unchanged. `build_map.py` still validates the same joined input and removes analytical low-count rates from the browser data. The layout moves the map before longer supporting sections on mobile. `check_lending_map.cjs` tests behavior with invented rows and a fake map; the real browser separately checks rendered geography. The map now uses tract boundaries without a street basemap after blocked tile requests were observed. Internet access still loads Leaflet. Rebuild the map after changing its template or helper script.


## Main map: trace a selection without losing evidence

The main screen now uses `property_map.js` and locally vendored Leaflet; the separate generated lending map still uses its existing external libraries. Browser geometry and evidence are separate: `loadView` displays a complete bounded city response, while `map_property` resolves the exact key from the checked city snapshot and exact geometry cache. `map_report` returns frozen facts/comparisons. Moving the map or locating a comparison does not rerank homes or rewrite a report.

| Browser member | Purpose |
| --- | --- |
| `mapCitation` | Accept HTTP/HTTPS citations; reject executable/local schemes. |
| `requestParcelView` | Read browsing progress with an abort signal and readable local API errors. |
| `containsMapView` | Validate and compare viewport envelopes before local reuse. |
| `parcelFingerprint` | Compare explicit geometry coordinates/type and parcel key independently of JSON field order. |
| `PropertyMap.constructor` | Hold one map, selected facts, layer groups and request counters. |
| `PropertyMap.text` | Insert strings as text nodes, never supplied markup. |
| `PropertyMap.status` | Announce browsing state and recoverable errors. |
| `PropertyMap.init` | Mount locally supplied Leaflet, parcel selection, scale, controls and prepared layers. |
| `PropertyMap.bindParcel` | Attach click/tooltip/keyboard behavior only to new paths and index their object IDs. |
| `PropertyMap.renderParcels` | Retain unchanged paths and update only changed, added or removed features. |
| `PropertyMap.clearParcels` | Clear geometry and its coverage/content-version metadata together. |
| `PropertyMap.canReuseView` | Avoid HTTP for a recent fully enclosing prepared area. |
| `PropertyMap.cancelView` | Cancel obsolete browser reads and scheduled progress as soon as map movement starts. |
| `PropertyMap.loadView` | Bound the newest viewport and start its saved/background read. |
| `PropertyMap.readView` | Render saved results, poll bounded progress and retain dated outlines on empty/failure. |
| `PropertyMap.toggle` | Show separately labeled archival/lending layers and their legends. |
| `PropertyMap.facts` | Format recorded facts while preserving zero and missing-value meanings. |
| `PropertyMap.history` | Render scoped reviewed cards with safe source links. |
| `PropertyMap.updateSelection` | Keep the selected address/return control and label visibility/location state aligned. |
| `PropertyMap.setSelectedGeometry` | Replace the subject outline, white halo and one permanent plain-text address label together. |
| `PropertyMap.locateSelected` | Clear an amber preview and return to the checked subject without changing frozen facts or notes. |
| `PropertyMap.showProperty` | Update facts/history, clear stale highlights and optionally focus/locate the home. |
| `PropertyMap.openReport` | Read frozen report facts and displayed comparisons into the panel. |
| `PropertyMap.locateSubject` | Locate the report subject without replacing its frozen facts. |
| `PropertyMap.locateComparison` | Locate a comparison without replacing the selected report or notes. |

A request counter is a sequence number: a response may change the screen only if it still belongs to the latest view, report or comparison choice. This matters because public requests can finish in a different order from the clicks that started them. `check_property_map.cjs` resolves invented responses backward to verify that protection. It also rejects a later request and verifies retained outlines plus the explicit incomplete-view/retry state. It also checks safe citation schemes and recorded numeric zeros. `openMapProperty` extends the existing pending switch choice to map clicks and any open editor; confirmed failed loads retain the previous work. Re-preparing an open editor keeps its form instead of replacing it.

Read the map template for structure, its CSS for the desktop/phone layout, this class for browser behavior, and `property_map.py` for trusted source checks. For a first small change, edit the map heading and reload. For a behavioral exercise, study the delayed-response test before changing a request counter. No new `.env`, database, accounts or valuation model are needed for this workspace.


## Why the map has a separate browsing cache

A cached browsing view is a short-lived convenience; a frozen evidence report is a durable record. `ParcelViewCache` keeps those purposes separate. Its lock protects in-memory worker/cache state, while network calls happen outside the lock. The method returns local data/progress immediately and starts at most one daemon worker. There is no queue of abandoned pans. Repeated callers poll that work rather than starting duplicate city downloads.

`OrderedDict` bounds in-memory entries and preserves recency. A SHA-256 checksum identifies cached bytes, with source/geometry validation checked separately. `tempfile` plus `os.replace` publishes only a complete file. The clock and worker launcher are passed into the constructor so tests can advance time and run queued test callbacks without real waits or network access. A source cooldown increases after repeated failures; valid nonempty data resets it. Empty responses never overwrite an earlier nonempty cache entry.

In the browser, `AbortController` cancels obsolete requests and enforces a local deadline. A sequence counter still ignores late results, because cancelling the browser does not guarantee the server stopped work. `readView` sends a forced refresh only once and limits automatic polling. No map-progress code reads or rewrites the notes editor. The [reliability guide](parcel-map-reliability.md) gives exact retention limits and a TEST ONLY failure preview you can run on Windows.


## Keeping the map smooth while moving

A viewport is the rectangle currently visible on screen. The city worker normally checks a rectangle with a 20% cushion per side, within existing size/count limits. The API reports the checked `coverage_bounds` and a `data_version` for its collection. Browser movement wholly inside that recent rectangle can reuse its already loaded outlines without HTTP. Other movements ask the server, which may find one enclosing saved window. Partial overlaps are never joined to manufacture coverage. A dense cushion falls back to the exact requested rectangle.

`parcelEntries` is a JavaScript Map keyed by city object ID. Reconciliation keeps existing Leaflet layers when their geometry/key fingerprint is unchanged, updates metadata in place, and creates/removes only changed features. A content version avoids repeating even that work for unchanged progress responses. The fingerprint uses explicit geometry type/coordinates rather than object field order. Tests retain layer identity across metadata/field-order changes and verify that changing one feature in a 500-feature collection replaces exactly one path. They measure operations, not an FPS guarantee.

Movement settles for 180 ms before a needed read. A ResizeObserver tells Leaflet when the real canvas changes, while a reserved compact toolbar and stable status area prevent avoidable layout changes. Check outlines explicitly requests a fresh check, including inside a recent area. The [reliability guide](parcel-map-reliability.md) explains current policy and the isolated source-call log used for browser verification.


## Learn property discovery

[The finder guide](property-finder.md) explains the visible controls. Study search before the nearby list: `property_lookup.search_properties` calls `address_tokens` and `address_matches` from the new `property_finder.py`. Tokenization splits a string into words; a small dictionary turns written words such as WEST and AVENUE into the forms used by the city. An iterator advances through recorded words so prefix matches must occur in the same order. The original strings are still displayed. Exact full parcel IDs take a separate path, so leading zeroes and ambiguity stay explicit.

The same module's `PropertyLabelCache` shares selected labels between local browser requests. An OrderedDict remembers recently used entries. Its Lock prevents two request threads from committing different staged caches at the same time. A successful CSV scan verifies the checked source hash before replacing the cache; a failed scan leaves its prior state intact. Copying the requested labels means a caller cannot mutate the stored entries. A source change invalidates earlier labels; the cache is capped at 2,000 entries and a request at 500 unique keys. This cache does not hold owner/mailing fields or alter frozen evidence.

`PropertyPicker` is the browser counterpart. It receives the existing PropertyMap object, rather than creating a second map or fetching a separate set of outlines. A JavaScript Map stores labels by taxkey. `visibleRecords` groups loaded layers whose bounding rectangles touch the screen, and paging limits the visible list to eight rows. Those are browsing candidates, not a complete neighborhood count. Its local filter searches displayed text/parcel digits; common written address forms belong in city-wide search.

| Helper in `property_picker.js` | Responsibility |
| --- | --- |
| `propertyLabel` | Use a unique recorded address or an explicit parcel-number fallback. |
| `filterPropertyRows` | Match displayed text tokens or a normalized grouped parcel ID within loaded rows. |
| `checkedPropertyLabels` | Require a complete, unique, requested, allowed-field batch before replacing browser cache/source state. |

| PropertyPicker method | Responsibility |
| --- | --- |
| `PropertyPicker.constructor` | Own label/source/request state, pagination, preview, hover and current selection controls. |
| `PropertyPicker.init` | Mount one passive preview layer and connect the nearby filter, pager and preview controls. |
| `PropertyPicker.canSelect` | Allow an authoritative exact lookup unless the checked label explicitly reports missing/duplicate records. |
| `PropertyPicker.visibleRecords` | Group nearby bounding-box candidates by taxkey and sort their labels. |
| `PropertyPicker.update` | Refresh nearby rows and request labels only when loaded keys/check time changes. |
| `PropertyPicker.loadLabels` | Cancel obsolete reads, enforce an eight-second deadline, validate replies and retain prior labels/dates on failure. |
| `PropertyPicker.decorateLayer` | Update one outline's plain-text tooltip and accessible selection label. |
| `PropertyPicker.decorateLayers` | Apply checked labels across existing paths and update an open preview's label. |
| `PropertyPicker.renderList` | Keep the selected-home summary, render eight nearby rows and link focus/hover with loaded outlines. |
| `PropertyPicker.refreshControls` | Update selected/preview badges in place and restore selected/missing/duplicate action constraints. |
| `PropertyPicker.highlight` | Reset the old hover/focus highlight and highlight matching visible rows and loaded parcel paths. |
| `PropertyPicker.preview` | Fit loaded geometry in dashed amber without changing checked facts, evidence or notes. |
| `PropertyPicker.clearPreview` | Remove the preview and optionally return focus to its trigger or nearby heading. |

`loadLabels` uses an AbortController to stop an obsolete local request and a numbered ticket to ignore a reply that still arrives late. Validation occurs before source/cache changes, so an incomplete newer batch cannot erase prior labels. Source modification/retrieval dates describe the MPROP labels, while geometry has its own check date. Strings enter the DOM as text rather than markup.

Locate uses the layers already in `parcelEntries`. Select goes through the existing `openMapProperty` guard and authoritative exact-key lookup. Red/purple/amber overlays are passive so they do not intercept an underlying parcel's click. The browser fixture checks that an invented unsaved note survives locating and cancelling a switch; only an explicitly confirmed successful selection changes the workspace. The new focused Node driver also covers page/filter behavior, malformed and stale replies, plain text, failure dates, focus return and restoring disabled ambiguous-row actions.


### Keep selected identity separate from browsing labels

The map's `selected` and `selectedHalo` layers contain the same exact-key browsing geometry with different passive stroke styles. `setSelectedGeometry` replaces both and removes the old tooltip before adding one new plain-text label at their bounding-box center. That center is a display anchor, not an independently established home coordinate. A missing/empty collection leaves no label. `updateSelection` checks whether that anchor is inside the viewport and updates the return-control state. These methods never edit source facts or report bytes.

Selected address labels come from `PropertyMap.property`, which can be frozen report facts. Nearby labels come from the separately checked MPROP batch. The picker's selected summary and selected outline tooltip preserve the selected identity while nearby rows retain their own source-dated labels. `rowControls` holds references to the eight visible items/badges; `refreshControls` updates their states without replacing an active row. Selecting the active outline only recenters it, so it cannot silently replace frozen facts with current records.

Show selected in list uses the current nearby ordering to choose a page after clearing the filter, then focuses the row. Hover/focus links already loaded layers and visible rows without a request. `loadView` refreshes the nearby list before any geometry read so slow/empty responses cannot leave the list tied to an old screen position. The 273-test suite includes the actual selected-label lifecycle, late/failed locations, current-selection action constraints and a covered pan with no HTTP.


## Learn the release checks

`test_app_http.py` uses an ephemeral loopback port: the operating system selects an unused local port rather than a fixed test address. A real client requests the same routes the browser uses. Invented catalog responses seed real checked snapshots; report, editor and packet builders then run normally. Packet bytes come back through HTTP and are checked against their manifest and original inputs. Mocking the unavailable external geometry keeps this check independent of the city's availability.

`test_serve_cli.py` starts a separate Python process with the documented command and empty explicit local paths. It verifies startup, missing sources, argument errors and an occupied port, then stops only that owned process. The Windows check exposed that standard address reuse can permit two listeners on one port there. The server override now disables Windows address reuse and establishes exclusive ownership before binding. This shows why independent platform checks and integration tests complement small unit tests.

A clean-source archive test runs without the development computer's ignored data/reports/environment, while using installed dependencies. CI additionally installs pinned requirements on fresh Windows/Linux runners. Neither substitutes for completing a file save or native picker interaction in a browser. [The beta checklist](beta-checklist.md) keeps those evidence categories separate.


## Follow an actual browser file transfer

The optional `browser_windows.py` driver uses `browser_fixture.py` to run a real local app against three invented checked parcels. `choose_file` clicks an HTML file control and handles its FileChooser event with a real path. `save_download` waits for the browser's download event and persists its file. `check_packet` reconciles each archive member with its manifest, exact notes bytes and original report files before extraction. `exercise` runs the UI sequence; `run` owns the browser, diagnostics and result record; `main` validates the channel/output and requires a Windows host. The ordinary unit suite needs no installed browser.

The editor's import now has an explicit byte boundary: read ArrayBuffer, decode strict UTF-8, parse JSON, then apply the existing notes schema/context and keep/replace rules. Strict decoding rejects invalid bytes before they can silently become replacement characters. Pasted input creates a UTF-8 Blob and follows the same path. ArrayBuffer is raw bytes; TextDecoder gives them text meaning; JSON.parse gives that text a structured value. Those three steps are different checks.

Both headless Windows channels passed fourteen recorded scenarios, including actual completed JSON/ZIP files and opened extracted links. The trace/result files use invented evidence only. Native Open/Save dialog clicks remain outside that headless driver and are covered by the separate native driver below. [The browser guide](windows-browser-checks.md) explains how to repeat the run and interpret its evidence.


## Follow a native Windows file dialog

The optional `native_windows_dialogs.py` driver adds a second boundary beyond browser event automation. `edge_executable` finds the installed browser; `ownership` checks an owner-window chain or process ancestry because modern Windows may put a file dialog in a broker process. `native_action` starts its Windows worker before triggering the page's file control, captures the owned dialog, enters an invented path when needed and clicks Open, Save or Cancel. The Open filename control and newer Save As control have different Windows IDs. `exercise` checks the actual app workflow with small native `choose` and `save` helpers, reusing only the earlier packet verifier. `run` owns the fresh profile/server/process and result record; `main` requires Windows and a new output folder.

A browser download event, a visible native dialog, a click on Save and a completed file are different observations. This driver checks stable nonempty saved bytes and then validates their meaning. Edge also has a browser Downloads panel before native Save As, and cancellation can leave a temporary `.crdownload`; the result distinguishes that pending browser state from a completed notes copy. These are optional test helpers, outside the unchanged 157-function/55-method production inventory and 273 ordinary tests. The [native guide](native-windows-dialogs.md) explains the setup, scenarios and observed-result limits.
