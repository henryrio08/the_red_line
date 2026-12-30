# Data notes

Keep original downloads in `raw/` and generated datasets in `processed/`. Git tracks these folders through their `.gitkeep` files, but ignores the datasets inside them.

## Planned sources

- HMDA mortgage application data for the first lending analysis.
- Historical redlining map boundaries for a later comparison.
- Census data for neighborhood context.

## First download: 2024 Milwaukee County HMDA data

- Publisher: CFPB / FFIEC HMDA Data Browser.
- Data year: 2024.
- Download date: December 19, 2026.
- Local filename: `raw/hmda_2024_milwaukee.csv`.
- Records: 31,163, plus a header with 99 columns.
- File size: 11,808,982 bytes.
- Geography: Milwaukee County, Wisconsin; county FIPS code `55079`.
- API filters: `years=2024`, `counties=55079`, and `loan_types=1,2,3,4` (all four supported loan types).
- Other filters: none. Application outcomes, loan purposes, and other fields have not been narrowed for analysis.
- Documentation: [HMDA Data Browser API](https://ffiec.cfpb.gov/documentation/api/data-browser/).
- County identifier reference: [Census Bureau QuickFacts](https://www.census.gov/quickfacts/fact/table/milwaukeecountywisconsin/POP010220).
- Download URL: <https://ffiec.cfpb.gov/v2/data-browser-api/view/csv?years=2024&counties=55079&loan_types=1,2,3,4>.
- SHA-256: `964d27189a271ee4668f95dbe6fd0331423affe0958cf07e6706dc3b0ae4f0bb`.

The downloaded file is unchanged. Every record has `activity_year=2024` and `county_code=55079`. Eleven records have `state_code=NA`; the remaining 31,152 have `state_code=WI`. Keep these missing values visible when exploring the data rather than silently discarding the records.

This is a county-filtered set of loan/application records, not a finalized set of applications for calculating denial rates. It includes all eight `action_taken` codes. Decide which outcomes belong in the analysis before calculating a rate.

To download the same query again from the project folder:

```sh
curl --fail --location \
  'https://ffiec.cfpb.gov/v2/data-browser-api/view/csv?years=2024&counties=55079&loan_types=1,2,3,4' \
  --output data/raw/hmda_2024_milwaukee.csv
```

Future downloads may differ if the published source changes; the date and checksum identify this local copy.

## Record each download

### Census 2020 Milwaukee tract boundaries

- Publisher and attribution: U.S. Census Bureau.
- Source: [TIGERweb Census 2020, Census Tracts layer 6](https://tigerweb.geo.census.gov/arcgis/rest/services/Census2020/tigerWMS_Census2020/MapServer/6).
- Vintage: January 1, 2020, as documented by the source layer.
- Local file: `raw/milwaukee_tracts_2020.geojson`.
- Local provenance: `raw/milwaukee_tracts_2020.metadata.json` contains exact queries, retrieval time, and checksum.
- Scope: GEOID prefix `55079`; state/county attributes are also checked.
- Coordinate system: longitude/latitude, requested as EPSG:4326.
- Verified features: 302 unique county tract polygons; no local geometry simplification.
- Reproduce with `python src/download_boundaries.py` from the project folder after installing requirements. Cached files are verified and reused; `--refresh` requests a new copy.

This uses the Census 2020 GeoJSON service instead of the Wisconsin-wide shapefile originally listed in the plan. It supplies the geometry needed for a tract-ID join without requiring a local shapefile reader. Historical area-overlap work remains a separate later stage.

### Download record template

Add an entry here when a source is selected:

- Dataset name and publisher:
- Source or download URL:
- Data year or release:
- Download date:
- Local filename:
- Geographic coverage and filters used:
- License or terms of use:
- Relevant field definitions and missing-value codes:

Keep raw downloads unchanged. Record transformations and output filenames when producing processed data. Confirm that geographic identifiers and boundary years match before joining datasets.

## Property snapshots

The separate city-property workflow uses the public CKAN datastore and selected fields, with resource IDs and source checks in [the property audit](../docs/property-data.md). Run `src/download_properties.py mprop` and `src/download_properties.py sales_2024` using the project's interpreter. These sources are City of Milwaukee only.

Each completed selected-field export is stored under ignored `data/raw/property_snapshots/DATASET/TIMESTAMP/` with `records.csv` and `metadata.json`. A `latest.json` pointer identifies the last completed snapshot. A default rerun verifies the cache; `--refresh` saves another snapshot without removing earlier copies. Null and empty API text become empty CSV cells. These exports omit owner names and mailing addresses and are not byte-identical copies of the full publisher CSVs.

Catalogs identify Creative Commons Attribution with no version specified. Reports retain city attribution, source URLs, modification/retrieval dates, selected columns, row counts, and checksums. Source data, snapshots, and generated property reports stay local and out of Git. See [the README](../README.md) for address-search and report commands.

## Historical geometry and curated text

Run `src/download_history.py --taxkey TEN_DIGIT_ID` using the project interpreter to obtain the Milwaukee 1937 archival areas and that parcel's city geometry. Sources and matching rules are recorded in [the history notes](../docs/history-data.md). The archive has 114 features, including two nonresidential categories. Geometry snapshots are versioned under ignored `data/raw/history_snapshots/` with provenance and checksum audits. `--refresh` retains prior versions.

Mapping Inequality's digitized polygons use CC BY-NC 2.5, separate from the public-domain archival scans. Preserve that credit and noncommercial license. Parcel geometry is credited to Milwaukee DOA.ITMD.GIS. Curated prose and citations in tracked `content/history_context.json` are reviewed source notes, not downloaded application data. Property-report JSON records their checksum and the geographic source versions used.

## Newer sales snapshots

`download_properties.py sales_2025` and `download_properties.py sales_2026` acquire separate pinned annual resources with their actual selected fields. Use `property_lookup.py --taxkey TEN_DIGIT_ID --sales-year 2026` (or 2025) to build that year's report. Default 2024 remains separate. See [newer-sales notes](../docs/newer-sales.md) for Windows commands and the observed coverage audit.

Newer CSVs retain `SoldasVacantFlag` with raw `0`/`1`; 2024 retains `SoldAsVacantLand` with `N`/`Y`. Literal `NULL` text stays text rather than becoming zero. Source date profiles retain monthly counts and future anomalies. Future dates are excluded from event displays and comparison eligibility using the snapshot retrieval cutoff; they remain in the original CSV. The 2026 December 23 acquisition has 3,870 rows, but nonfuture records extend only through October 25. Do not label the download date as complete sales coverage.

Regenerated property JSON uses format version 2 with `sales`, `sales_period`, and the selected annual source key. Newer filenames append `_sales_YEAR`; baseline 2024 filenames remain unchanged. Raw files and generated reports are still ignored by Git.

## Comparison location geometry

`prepare_comparison_locations.py --taxkey TEN_DIGIT_ID --sales-year 2026` derives the displayed comparisons from verified source/rule inputs and downloads exact parcel polygons for that set plus the subject. It reuses the existing `data/raw/history_snapshots/parcels/` cache, including parcel data previously prepared for history. No new data dependency or API key is needed. Match `--history-dir`, year, and any custom rules with report generation.

Only prepared local geometry is read by the report builder. Geometry checksums, version IDs, source timestamps, retrieval times, centroid method, and descriptive distances are retained in `comparison_review`; the actual geometry remains in ignored snapshots. Record checks retain original sale/current values. Condition observations are not collected or saved by this feature. See [review notes](../docs/location-condition.md).

## Local evidence exports and notes

`build_evidence_packet.py --report reports/property_TAXKEY_sales_YEAR.json` consumes a completed report pair without refreshing any sources. For the default 2024 report, use its original `property_TAXKEY.json` filename. Versioned output folders and portable ZIPs live under ignored `reports/evidence_packets/`.

The ZIP includes the focused summary, complete original HTML/JSON, manifest, reading instructions, and optional explicitly supplied notes. It does not include bulk raw city CSVs or geometry files; their identities/provenance remain in the original audit. `content/evidence_notes.example.json` is an empty invented-ID example; put working notes under ignored `data/raw/evidence_notes/`, update the subject/year, and follow [the notes schema](../docs/evidence-packet.md). Notes are unverified, and references/attachments are not fetched.

## Local notes editors

`build_notes_editor.py --report reports/property_TAXKEY_sales_YEAR.json` creates a versioned, self-contained editor under ignored `reports/notes_editors/`; baseline 2024 reports keep their original filename. Exact report HTML/JSON and optional preloaded notes are copied alongside it. Working form data stays in the browser; JSON downloads are the portable saved copy, and optional drafts use context-scoped local browser storage. Nothing submits notes to a server.

Save downloaded JSON under ignored `data/raw/evidence_notes/` and explicitly pass it to the packet builder with `--notes PATH`. Browser drafts are not automatically exported or read by Python. The authoritative notes schema stays format version 1. See [the editor guide](../docs/notes-editor.md).

## Local app outputs, revision audits and national benchmark

`src/serve.py` connects the checked tools through a loopback browser app. Its versioned reports/editors/packets and full source-change audits stay under ignored `reports/app/`. Reading a saved report does not update its source versions. A source refresh preserves prior CSV snapshots and requires a separate report build to use new data.

`src/snapshot_changes.py DATASET --before SNAPSHOT_ID --after SNAPSHOT_ID` compares two explicit checked versions. Property rows match exact taxkeys; sales rows compare API IDs within a pinned annual resource, with publisher-reassignment limitations disclosed. Repeated-parcel sales remain separate rows. Event, source modification and retrieval dates remain separate.

`src/mortgage_rates.py --refresh` retrieves the official Freddie Mac PMMS page into ignored `data/raw/mortgage_rates/`, preserving original bytes, a checksum, the labeled national fixed-term values, publication date and retrieval time. It is national weekly context, not current local quotes. The app has an explicit benchmark refresh and optional periodic publisher checks while its server runs. See [the local app guide](../docs/local-app.md) for setup and [release status](../docs/release-status.md) for data-access limits.


## Historical local mortgage rates

`local_mortgage_rates.py` reads the existing 2024 HMDA CSV without changing or downloading it, selects an explicit conforming conventional 30-year fixed one-unit origination group, and saves versioned aggregate summaries under ignored `data/processed/local_mortgage_rates/`. The local app copies a checked aggregate audit to `reports/app/historical_rates/`. No application rows are exported by this branch. The cache verifies both summary bytes and the raw input hash; replacing the raw file requires a rebuild. See [definitions, counts and limitations](../docs/historical-local-rates.md).


## Daily latest-conveyance selection

`src/download_properties.py conveyances` requests only parcel/address/date/type fields from the pinned City MPROP resource. It saves a separate immutable cache under ignored `raw/property_snapshots/conveyances/`, leaving the existing property-facts schema intact. Owner/mailing fields and transfer fees are omitted. The frozen profile partitions missing, unsupported and future dates, retains raw codes and displays accepted months only. No price, confirmed market-sale status or complete event history is inferred. [The transfer guide](../docs/live-transfers.md) records source terms, date precision, Windows commands and reference counts. App refresh/change audits remain under ignored `reports/app/updates/`.


## Public state-price XML imports

The original DOR public XML export stays at the input location you choose, outside Git. It can contain party/mailing/financing data; the importer copies none of those fields. Default owner-free selected snapshots and checksum pointers live under ignored `reports/app/state_sales/`, alongside other local app outputs. Each records the exact input hash/size, import time, declared selection, both source dates, raw price/value states, complete parcel scope and review codes. Each new import is a separate selection, not a merge or a new-event alert. Read [the source contract and Windows import steps](../docs/retr-prices.md).


## Automatic state-price observation history

Completed local public XML files can be watched with `--state-price-inbox PATH`. The selected owner-free history is stored under ignored `reports/app/state_sales/automatic/` by default, with immutable versions and a checked pointer. Source hashes and local first-observed times describe file observations, not authenticated transactions or amendment precedence. Files in the inbox are not modified, copied or removed. Conflicts retain all observed variants; missing rows in a partial export do not delete prior observations. [Automatic intake](../docs/automatic-prices.md) records limits and the separate remote-download requirement.

## Public monthly raw archives

The optional monthly browser helper writes each validated original XML plus `acquisition.json` below ignored `data/raw/retr_monthly/`, using a new acquisition directory. These raw files contain source party/mailing information and are never served through the local app. Selected city data and monthly scope/hash audits are stored separately in the existing ignored state-price snapshots; they omit those party fields. The independent streaming command can also read a completed file directly from Downloads without copying it. [The monthly workflow](../docs/monthly-prices.md) records commands, bounds, exact November reference and the difference between a real browser-tool acquisition and the optional helper's remaining live-command check.
