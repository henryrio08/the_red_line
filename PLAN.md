# The Red Line project plan

Updated December 29, 2026.

Build a tool that helps Milwaukee residents and advocates examine valuations and the legacy of redlining. The [product vision](docs/product-vision.md) sets the product priorities: an address report with property facts, sourced history, transparent comparisons, and evidence people can use. The audited lending map below is its first completed analytical foundation. The assistant records explanations in the [file guide](docs/file-guide.md) and [learning guide](docs/learning-guide.md), so the user can learn and modify the finished code.

**Current checkpoint: a usable local address-to-evidence app and a separate audited lending-map pipeline are implemented.** The app connects search, frozen reports, history/comparison review, map preparation, saved reports, file/paste notes, evidence ZIPs, source-change audits, optional publisher checks, national weekly context, a daily latest-conveyance watch and a separate fixed-product 2024 local-rate table. The suite has 215 local tests across 31 modules; earlier Windows/Linux intake CI passed, with monthly check results recorded separately as observed. See [Resume here](docs/next-session.md). Automatic priced-transfer acquisition with verified amendment identities, current neighborhood quotes, public hosting and valuation research remain separate work; the broader project is not declared complete.

## Product roadmap after the lending baseline

| Order | Deliverable | Readiness check |
| --- | --- | --- |
| 1 | Property/sales source audit | Verify parcel keys, physical fields and units, transaction definitions, coverage, reuse conditions, and publication lag. |
| 2 | Address/parcel facts view | Show sourced facts and dates; make city-only coverage explicit within the county-wide project. |
| 3 | Historical context cards | Verify archival geography and write short, cited explanations; preserve unmapped/uncertain cases. |
| 4 | Transparent comparisons and evidence export | Expose comparison properties, selection rules, physical differences, dates, assumptions, and uncertainty. |
| 5 | Repeatable updates | Version snapshots, reconcile corrections, and show event/publication/retrieval times before automating refreshes. |
| 6 | Rate context | Separate national weekly benchmarks from historical local HMDA rates; verify any future current local quote feed. |
| 7 | Optional valuation research | Evaluate baselines, uncertainty, geographic/time holdouts, and group errors; distinguish price prediction from a fair-value claim. |

This order supersedes the earlier assumption that a lending ML exercise would define the finished app. The analytical milestones below remain supporting work. Census context and historical exposure should support the address-report purpose. No automatic price adjustment based on race or archival grade is planned.

Steps 1–4 have an initial local CLI/report implementation, with checks in [the property audit](docs/property-data.md), [history notes](docs/history-data.md), and [comparison method](docs/comparison-method.md). D5 is the first reviewed local description. The comparison cohort covers one-unit residential parcels across the city and retains every source-row outcome and ranked candidate in JSON. Approximate parcel-center distances and sale/current recorded-fact review are implemented. A focused printable evidence packet and portable ZIP now preserve complete source audits and optional unverified dated observations. A local notes editor now supports import/download, dated observations/questions, and explicit context-scoped browser drafts. Attributable condition evidence and practical packet review remain useful next steps. Manual refresh supports pinned 2024/2025/2026 resources with date profiles, raw schema adapters, frozen future-date exclusion, and separate report outputs. See [newer-sales notes](docs/newer-sales.md). The review layer exposes distance, differing/unresolved records, source dates, and unanswered condition questions without reranking or price adjustments; see [review notes](docs/location-condition.md). Evidence export validates one frozen report, records included/omitted comparisons, and packages the original HTML/JSON with a manifest; see [packet notes](docs/evidence-packet.md). A loopback browser app now connects search, saved reports, geography preparation, notes and packets. Verified snapshot diffs and opt-in publisher checks support repeatable updates, with dated national PMMS context and a separate audited historical local-rate table for a fixed 2024 product. A verified live transfer feed, current neighborhood quotes, public hosting and fair-value research remain separate work. See [the local app guide](docs/local-app.md) and [release status](docs/release-status.md).

## What the project will answer

The first question is how 2024 mortgage denial rates vary across Milwaukee County for a consistent home-purchase application cohort. The next questions concern associations with historical HOLC map coverage and contemporary neighborhood conditions, followed by a model comparison on held-out areas.

The finished project should make its data choices understandable: which applications were counted, which tracts have enough observations, what historical map coverage means, and which conclusions the analysis supports. See [the methods plan](docs/methods.md) for the proposed definitions and source references.

## Releases and milestones

| Step | Result | Ready to move on when |
| --- | --- | --- |
| 1. Read the CSV | `explore.py` prints headers and record count | It finds 99 columns and 31,163 data records. |
| 2. Inspect the records | Year, geography, outcomes, and missing categories are summarized | Counts reconcile to the download; unfamiliar codes have definitions. |
| 3. Define the cohort | Repeatable filters and an exclusion-count table | The scope can be explained in plain language and tested on a tiny example. |
| 4. Summarize by tract | Counts, rates, display status, and county metadata | Tract totals plus unlocated records reconcile, and rates handle zero denominators. |
| 5. Make the first map | A county tract map with counts and a legend | Identifier matches are audited and selected map values agree with the summary table. |
| 6. Add Census context | A few tract measures with their period and uncertainty | Unique keys, missing values, units, and joins are checked. |
| 7. Add historical context | HOLC overlay, tract exposure shares, and coverage measures | Source terms, mixed tracts, unmapped areas, and area denominators are clear. |
| 8. Compare models | Baseline and logistic models evaluated on held-out areas | Splits prevent tract overlap and feature sets are evaluated on comparable data. |
| 9. Publish the project | Map, methods, source credits, results, and reproduction instructions | A fresh checkout can reproduce the intended outputs and the public page works. |

Steps 1–5 produce a useful first release. Steps 6–7 complete the historical and neighborhood comparison. Step 8 is an optional lending-analysis research component, separate from the later property-valuation research in the product roadmap. A more complex model needs a useful question and a defensible evaluation. Dates can be added around the user's availability rather than guessed now.

Steps 1–5 are complete for the current cohort. The scripts reproduce 7,783 decisions, preserve the unlocated record in county totals, and match all 295 observed tract IDs to 302 Census 2020 boundaries. The first map displays 174 tract rates, labels 121 low-count tracts separately, and includes 7 boundaries without eligible decisions. Exemption sensitivity and the final choice of display threshold remain analysis tasks before publishing findings.

## Pipeline

```mermaid
flowchart TD
    A[HMDA download] --> B[Inspect and validate]
    B --> C[Application cohort]
    C --> D[Tract counts and rates]
    E[Tract boundaries] --> F[First lending map]
    D --> F
    D --> G[Tract context table]
    H[ACS estimates and uncertainty] --> G
    I[HOLC polygons and coverage] --> G
    G --> J[Historical and neighborhood comparisons]
    C --> K[Models evaluated on held-out areas]
    G --> K
```

Keep raw sources unchanged. Store generated tables under `data/processed/`, where they are already ignored. Keep source information, filter definitions, and important checks in the repository. The browser map should use prepared aggregate data rather than downloading and processing application records for each visitor.

## Tools to introduce as needed

| Stage | Tool | Purpose |
| --- | --- | --- |
| First exercise | Python standard library | Learn the CSV's structure with the environment already installed. |
| Cohorts, summaries, and geographic ID joins | Python standard library | Implemented using CSV/JSON, dictionaries, and shared validation. |
| Later table analysis | pandas, if needed | Its [official introduction](https://pandas.pydata.org/docs/user_guide/10min.html) covers filtering and grouping. |
| Historical spatial intersections | GeoPandas, later | Align coordinate systems and calculate area overlaps when historical polygons are introduced. |
| Interactive map | Folium | Build an HTML map with GeoJSON, popups, and layers; [the official guide](https://python-visualization.github.io/folium/latest/getting_started.html) shows HTML export. |
| ML phase | scikit-learn | Build preprocessing pipelines and compare models with grouped validation. |
| Publishing | GitHub Pages | Host the generated static page using the existing repository; [GitHub documents static-site hosting](https://docs.github.com/en/pages/getting-started-with-github-pages/what-is-github-pages). |

Add dependencies when a milestone first uses them and record the versions that work in the local Python environment. A database and a web backend can wait until the project has a concrete need for them. Notebooks can support exploration; reusable transformations should eventually live in scripts.

The current data task needs no `.env`. Census API credentials, if used later, belong in local configuration with an empty example entry added at that stage. Basemap choices also need current attribution and access terms checked when the map is built.

## First map design

The initial map has one fixed cohort and lending year. The main question, year, and cohort description are visible alongside it. It is generated locally as `reports/lending_map_2024.html`; hosted publication is still a later milestone.

- Color tracts by denial rate using a sequential palette and a labeled scale.
- Show eligible decisions and denials in each tract's popup, alongside its rate when the count meets the display threshold.
- Distinguish low counts, no eligible decisions, and join problems. None should appear as a measured zero denial rate.
- Show county totals, records without a usable tract, and map coverage so visitors can understand what is visible.
- Provide a small table alternative and a nearby explanation of the denominator.

In the later release, add historical boundaries as a separate layer and Census context in the tract details. Keep historical grades visually distinct from modern rates. A toggle is easier to interpret than blending both color scales into one surface. Rates for mixed tracts remain tract statistics; an overlay does not locate individual applicants within historical polygons.

Potential filters, extra years, lender comparisons, and richer charts should wait until the fixed-cohort map is reproducible. Each new filter requires the denominator and low-count display rule to remain correct.

## Feasibility findings that affect the design

The [local data audit](docs/data-audit.md) found 7,783 records in the proposed primary cohort. One lacks a tract identifier. Among the remaining records, 174 of 295 syntactically valid tract identifiers meet a proposed 20-decision threshold, before any boundary join. This makes visible sample-size and coverage information part of the first map design.

Keep 2024 as the lending year while building the first version. If later maps need more observations, compare explicit alternatives: pooling additional years with a clear period label, using a broader separately named cohort, or publishing fewer rates. Do not silently change scope to fill gaps in the map.

Historical exposure needs a geographic match rather than a guessed grade. Prefer a documented 2020 tract crosswalk if its fields and denominators fit the analysis; otherwise calculate and validate overlaps. The exact Milwaukee historical artifact still needs selection at that milestone.

## Suggested script responsibilities

The exploration, preparation, summary, boundary-download, join, and map files are implemented. The context and modeling files will be introduced at their milestones.

| Script | Responsibility |
| --- | --- |
| `hmda.py` | Share cohort definitions, CSV checks, paths, and rate calculations. |
| `explore.py` | Inspect the local CSV and print diagnostic counts. |
| `prepare_hmda.py` | Apply a named cohort definition and report exclusions. |
| `summarize_tracts.py` | Produce tract counts, rates, and county metadata. |
| `download_boundaries.py` | Fetch and verify the Census 2020 county polygons. |
| `join_boundaries.py` | Join summaries to boundaries and reconcile geographic coverage. |
| `prepare_context.py` | Prepare Census context and historical exposure with audited joins. |
| `build_map.py` | Render prepared summaries and geometry into an HTML map. |
| `compare_models.py` | Run the recorded split and feature-set comparisons. |

Add a small orchestration command only once the separate steps work. Preserve the early exploration script as a useful diagnostic rather than refactoring it before the user has learned from it.

## How we will work through it

Implement coherent changes file by file and save a walkthrough of each file in `docs/file-guide.md`. Explain its inputs, outputs, important Python concepts, and why the project needs it. The assistant may continue across files while the user is away. Introduce tests when they protect a real rule, such as the denominator, a filter, or a join.

Commit coherent completed steps with casual, lowercase messages such as `load the hmda csv`, `count the application outcomes`, or `add the first tract map`. Push after every two or three commits. Keep downloaded data, real environment values, and the virtual environment out of commits.

## Choices to revisit at their milestone

| Choice | Working default | What could change it |
| --- | --- | --- |
| Geography and year | Milwaukee County, 2024 | A clearly stated research need for another scope. |
| Primary cohort | Defined home-purchase cohort in the methods plan | Exemption sensitivity and the user's intended question. |
| Minimum displayed tract count | 20 decisions | Coverage comparison at 10, 20, and 30, with the final choice documented. |
| Historical exposure | Grade shares plus mapped coverage | The available crosswalk's definition and a boundary audit. |
| Census acquisition | A few tables, downloaded or queried once | Whether repeatable API access is useful enough to add a key. |
| ML complexity | Constant baseline and regularized logistic regression | Evidence that a carefully evaluated extra model answers a useful question. |
| Public presentation | Static HTML map and a short methods/results page | A later interaction that cannot be supported by prepared data. |

The local workflow is usable and cross-platform code checks pass. The next product work needs completion of the native picker check, a verified timely-transfer/current-local-quote source, and attributable packet/history review; public hosting and valuation research remain separate decisions. Historical excerpt coverage can continue through source review. See the [product vision](docs/product-vision.md) for the purpose and the [checkpoint](docs/next-session.md) for the implemented baseline.


## Daily transfer extension

The [daily conveyance watch](docs/live-transfers.md) is implemented with an independent selected-field contract, strict date states, frozen cutoff/profile, taxkey-based revision audits, bounded address/parcel filtering and explicit/optional periodic refresh. The current-source observation has no price or instrument identity, so it cannot replace annual priced comparison sales or establish a complete live transaction feed. The next sales-source milestone remains permitted priced-event ingestion with corrections, stable identities and measured publication coverage.


## Current reported-price source extension

[State public XML reports](docs/retr-prices.md) now supply a supported manual price import with separate source dates, selected scope, complete nested parcel lists and review flags. The app displays the selected data and its owner-free audit, preserving annual comparisons and old evidence. [Source checks](docs/sale-price-sources.md) found a matching city/state price with conflicting dates and a December government-transfer price. This completes a usable current-price import route, not an automatic or complete live-sales feed. Vendor API access, amendment identity, measured publication behavior and broader reuse suitability remain open source work.


## Automatic local price processing

[Automatic intake](docs/automatic-prices.md) now detects stable local public XML exports, seeds checked manual data, accumulates overlaps/variants and updates the price view while the server runs. It preserves unresolved conflicts instead of choosing a newest-file winner and retains observations omitted from partial exports. File/error/retry/history-integrity and actual no-reload browser checks are implemented. This automates local processing and display; fully unattended remote state acquisition remains an external access contract, not a completed feed.

The [DOR developer-package investigation](docs/dor-downloads.md) distinguishes credentialed identifier-based retrieval from public exports. The later approved historical inspection now verifies a separate monthly XML route: actual November statewide download, bounded streaming city import and real app accumulation. [The monthly guide](docs/monthly-prices.md) covers an operator-assisted browser helper with a completed live Mac/Chrome run and checked replay behavior. Fully unattended acquisition is not implemented. Existing history preserves unresolved variants; no unsupported current-version or coverage claims are added.


## Main map workspace checkpoint

The primary app now opens the interactive parcel map. Exact property facts/history, frozen comparisons, notes and packet summaries open alongside it; phones place the map first. Public parcel requests are bounded and source-checked, optional historical/lending layers retain distinct meanings, and an open editor participates in the keep/switch choice. The [app guide](docs/local-app.md), [complete breakdown](docs/project-breakdown.md), [learning reference](docs/learning-guide.md) and [file notes](docs/file-guide.md) explain the implementation. The remaining source, review and hosting work stays in [release status](docs/release-status.md).
