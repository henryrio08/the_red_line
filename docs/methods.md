# Data and methods plan

December 20, 2026. This is the working design for the first analysis. The [project plan](../PLAN.md) gives the implementation order; the [data audit](data-audit.md) checks whether the proposed scope is practical.

Implementation update, December 21: the shared cohort definition, audited preparation script, and tract aggregation are implemented. The [file guide](file-guide.md) explains the code and commands. Geographic boundary joins, exemption sensitivity, historical/Census context, and modeling remain later work. The 20-decision display threshold remains a working choice for the first map.

Implementation update, December 22: the 2020 boundary download, audited ID join, and first local interactive map are complete. All 295 observed tract IDs match the 302 Census polygons. The report keeps low counts and no eligible decisions visually distinct, while preserving one unlocated decision in county totals. Historical/Census context, exemption sensitivity, modeling, and hosted publication remain later work.

## Research questions

1. How do 2024 home-purchase denial rates vary across Milwaukee County census tracts within a consistent application cohort?
2. How do these patterns relate to historical HOLC map coverage and contemporary neighborhood conditions?
3. Does adding neighborhood context and historical exposure improve a model's performance on held-out areas?

The unit of the lending analysis is an application record. Maps summarize records by the property's reported tract. A record count is not a count of unique people, households, or properties.

The first two questions describe associations. A model comparison answers a prediction question under its evaluation design. Neither establishes a causal effect of historical redlining or a finding of unlawful treatment by a lender. Research that estimates historical effects uses additional identification strategies; [Aaronson, Hartley, and Mazumder](https://www.chicagofed.org/publications/working-papers/2017/wp2017-12) provide a useful example for later reading.

## Data sources

| Source | Role | Acquisition plan |
| --- | --- | --- |
| [HMDA Data Browser API](https://ffiec.cfpb.gov/documentation/api/data-browser/) | 2024 lending records | Already downloaded locally; retain the source URL, query, retrieval date, and checksum in `data/README.md`. |
| [2020 TIGER/Line tract files](https://www2.census.gov/geo/tiger/TIGER2020/TRACT/) | Tract boundaries | Download the Wisconsin file `tl_2020_55_tract.zip`, then select Milwaukee County and audit identifier matches. |
| [2020–2024 ACS five-year data](https://www.census.gov/data/developers/data-sets/acs-5year.html) | Neighborhood context | Acquire a few tract-level tables with estimates, margins of error, and annotations. |
| [Mapping Inequality downloads](https://dsl.richmond.edu/panorama/redlining/data) | Historical polygons and possible tract crosswalk | Select the Milwaukee map and confirm its year, fields, extent, and terms when downloading. |

The HMDA source and 2020 county tract polygons have been downloaded into this project. Boundaries are acquired as GeoJSON from the [Census 2020 TIGERweb tract layer](https://tigerweb.geo.census.gov/arcgis/rest/services/Census2020/tigerWMS_Census2020/MapServer/6), rather than the Wisconsin-wide shapefile originally proposed. Source metadata records the vintage, query URLs, coordinate system, feature count, and checksum. Historical polygons and ACS tables remain acquisition tasks.

### Geographic and time alignment

Use an 11-character tract identifier throughout. Construct ACS identifiers from the state, county, and tract components; inspect the actual key in boundary files. Join by identifier with explicit uniqueness checks, keeping an unmatched-record report.

The [2024 FFIEC Census documentation](https://www.ffiec.gov/sites/default/files/data/census/cen2024_16JLUY24.pdf) identifies 2020 Census tract geography and older demographic inputs, including 2016–2020 ACS data. Do not label the neighborhood columns already included with HMDA as newly measured 2024 Census conditions. A separate ACS join will retain its own vintage and field names.

The ACS period is 2020–2024, not a measurement taken only in 2024. Geography matches must still be checked even when datasets use a common Census baseline. Preserve the county scope: a county map includes places outside the City of Milwaukee, and historical map coverage must be measured separately.

## Proposed primary application cohort

Use all four loan types, while fixing the other product and property characteristics below. These values follow the [HMDA schema](https://ffiec.cfpb.gov/documentation/publications/modified-lar/modified-lar-schema); the literal column spellings follow our downloaded CSV.

| Field | Included values |
| --- | --- |
| `activity_year` | `2024` |
| `county_code` | `55079` |
| `action_taken` | `1`, `2`, `3` |
| `loan_purpose` | `1` |
| `occupancy_type` | `1` |
| `lien_status` | `1` |
| `construction_method` | `1` |
| `total_units` | `1`, `2`, `3`, `4` |
| `reverse_mortgage` | `2` |
| `open-end_line_of_credit` | `2` |
| `business_or_commercial_purpose` | `2` |

This defines home-purchase decisions for first-lien, principal-residence, site-built properties with one to four units, affirmatively reported as closed-end, non-reverse, and not for business purposes. Save a count after every filter and a reason for each exclusion. Treat code `1111` as exempt; do not convert it to either yes or no.

Start the learning exercise with the whole CSV. Introduce these cohort filters only after the reader and outcome counts work. Before publishing results, compare the strict cohort with a labeled sensitivity cohort that retains otherwise eligible exempt product flags. Keep different loan types available for later stratified comparisons so product mix remains visible.

## Denial rate and aggregation

For this project's primary metric:

```text
eligible decisions = originations + approvals not accepted + denials
denial rate = denials / eligible decisions
```

The outcome codes distinguish purchases, withdrawals, incomplete files, and preapproval-only outcomes from these decisions. Keep their counts in the audit, outside this denominator. Describe the displayed rate as conditional on a recorded decision within the chosen cohort.

Aggregate counts first, then calculate rates. A county rate is the county denial count divided by the county decision count, not the average of tract percentages. Missing tract identifiers remain in county totals with a separate unlocated count; tract totals plus that count must reconcile to the county total.

Propose 20 eligible decisions as the initial minimum for displaying a tract rate. This is a project choice about stability, not an official reporting requirement. Compare coverage at 10, 20, and 30 before settling the public display rule. Keep the threshold in metadata and make low-count areas visible as such. Zero decisions gives a missing rate, not 0%.

A later uncertainty display can use Wilson intervals under a binomial working model. Such intervals would describe rate stability under that model, not all uncertainty from reporting coverage, repeat applicants, geographic aggregation, or selection into applying. Always show counts alongside percentages.

### Tract summary fields

| Field | Meaning |
| --- | --- |
| `geoid` | String tract key |
| `year`, `cohort_id` | Lending year and versioned cohort definition |
| `n_originated`, `n_approved_not_accepted`, `n_denied` | Eligible outcome counts |
| `n_decisions`, `denial_rate` | Denominator and rate stored on a 0–1 scale |
| `display_denial_rate` | Rate for display, blank below the selected minimum |
| `display_status` | `enough_data` or `low_count` for observed IDs; the joined map also has `no_eligible_decisions` for boundaries without eligible records in the summary |

Keep county-level audit totals and unlocated counts in a separate metadata record. Do not repeat county totals on every tract and accidentally sum them later.

The aggregation CSV contains only observed tract IDs with usable syntax. The joined GeoJSON starts from the full boundary set and adds `no_eligible_decisions` for boundaries absent from that complete, audited summary. Summary IDs without a boundary stay in the join audit with their counts. Preserve `geoid` as a string when loading the summary, including if a spreadsheet application tries to infer numeric columns.

## Census context

Start with a small set of interpretable variables. Preserve the estimate, margin of error, and relevant annotations for each component.

| Measure | ACS fields | Definition reference |
| --- | --- | --- |
| Median household income | `B19013_001E`, `B19013_001M` | [B19013](https://api.census.gov/data/2024/acs/acs5/groups/B19013.html) |
| Poverty share | `B17001_002E` / `B17001_001E`, with component MOEs | [B17001](https://api.census.gov/data/2024/acs/acs5/groups/B17001.html) |
| Owner occupancy share | `B25003_002E` / `B25003_001E`, with component MOEs | [B25003](https://api.census.gov/data/2024/acs/acs5/groups/B25003.html) |
| Non-Hispanic Black alone population share | `B03002_004E` / `B03002_001E`, with component MOEs | [B03002](https://api.census.gov/data/2024/acs/acs5/groups/B03002.html) |
| Hispanic or Latino population share | `B03002_012E` / `B03002_001E`, with component MOEs | [B03002](https://api.census.gov/data/2024/acs/acs5/groups/B03002.html) |

The poverty denominator is people for whom poverty status is determined; the housing denominator is occupied housing units. Keep these universes explicit. Handle Census special negative values and annotations before numeric calculations, retain missing values, and use Census guidance for uncertainty on derived proportions rather than averaging component MOEs. The [ACS developer documentation](https://www.census.gov/data/developers/data-sets/acs-5year.html) links the relevant technical and annotation guidance.

The current Census documentation requires an API key for API data queries. A manual table download is an alternative for the first pass. If automated access is added, create an empty `.env.example` entry for the key at that milestone, keep the real key local, and avoid printing URLs containing it. No credentials are needed for the current HMDA exercise.

Use these variables as neighborhood context. A tract's composition does not identify an individual applicant's race, income, or circumstances.

## Historical redlining layers

Mapping Inequality provides historical polygons and advertises crosswalks to 2010 and 2020 tracts. Its [download page](https://dsl.richmond.edu/panorama/redlining/data) distinguishes public-domain archival scans from spatial and georectified data offered under CC-BY-NC terms. Record attribution and terms for the exact file used in a public map; keep that source license separate from any future code license.

First show historical polygons as a distinct overlay. For quantitative comparison, inspect the available 2020 crosswalk and its area denominator. If it cannot support the required measures, calculate intersections in a documented equal-area projection using [GeoPandas overlay operations](https://geopandas.org/en/stable/docs/user_guide/set_operations.html), then return display geometry to WGS84. [GeoPandas projection guidance](https://geopandas.org/en/stable/docs/user_guide/projections.html) explains CRS handling.

Retain shares for grades A, B, C, and D, plus historical coverage. For an overlay we calculate ourselves, define each whole-tract grade share as the grade intersection area divided by tract geometry area, and coverage as the historical-map union intersection area divided by tract geometry area. A share within the mapped area uses that covered area as its denominator and is missing when coverage is zero. Document different definitions if using a supplied crosswalk. Water-heavy coastal tracts need particular attention to the area denominator. Track overlapping polygons and geometry repairs so grade areas are not counted twice.

An area outside the historical map is unmapped, not grade A. A tract that intersects several grades remains mixed. Avoid assigning a grade using only the tract centroid. The [source crosswalk workflow](https://github.com/americanpanorama/Census_HOLC_Research/blob/main/README.md) notes that proportional allocation assumes uniform distribution; do not turn area-weighted fractions of modern loans into observed loan locations within historical zones.

Our defensible comparison is between a tract's historical area composition and its modern lending summary. Public HMDA geography does not reveal where each loan falls inside the tract. Document how much of the county, the eligible records, and the displayed tracts falls within historical coverage.

For local background, the [UW Applied Population Lab's Milwaukee account](https://apl.wisc.edu/shared/tad/redlining-milwaukee) discusses the 1938 map and its discriminatory classifications. Present archival grades as historical classifications, rather than current judgments about neighborhoods.

## Planned ML comparison

Complete the descriptive map and joins before modeling. Use denial as the positive outcome and combine originated and approved-but-not-accepted records as the other class, within the same cohort. The task is retrospective research on held-out areas; ACS releases available after the lending year do not support a claim of real-time prediction in 2024.

Begin with a constant-probability baseline, then regularized logistic regression. Compare nested feature sets on identical rows and splits:

1. A small set of recorded application characteristics: applicant income, loan amount, loan type, and unit count, after checking their definitions and missingness.
2. The same characteristics plus selected ACS context.
3. The same features plus historical coverage and grade shares, with an unmapped indicator. Historical exposure must have measured support in both evaluation sets.

If feature availability changes the usable records, report the exclusion counts and compare models on a common set as well. The [CFPB disclosure guidance](https://files.consumerfinance.gov/f/documents/HMDA_Disclosure_FPG_--_Final_12.21.2018_for_website_with_date.pdf) excludes actual credit scores from public HMDA data. Model-type fields are not substitute credit scores, and the analysis will not observe every underwriting factor.

Use a reference grade when encoding the composition of historical shares. Compare adding coverage alone with adding grade composition, and examine a mapped-area subset, so an apparent gain from map coverage is not automatically described as a gain from historical grade. Check measurement units before engineering features: the [public HMDA field definitions](https://ffiec.cfpb.gov/documentation/publications/loan-level-datasets/lar-data-fields/) report income in thousands of dollars and loan amount in dollars.

Exclude denial reasons, action codes used to construct the label, purchaser type, interest rates, origination charges, and other outcome-dependent fields from predictors. Review DTI, property value, LTV, automated-underwriting fields, and their missingness before any later inclusion. Exclude tract denial rates or any outcome aggregates calculated using evaluation records. Fit imputation, encoding, and scaling inside the training pipeline, following [scikit-learn's leakage guidance](https://scikit-learn.org/stable/common_pitfalls.html).

Keep every tract together when splitting data. [GroupKFold](https://scikit-learn.org/stable/modules/generated/sklearn.model_selection.GroupKFold.html) enforces non-overlapping groups; neighboring tracts can still be related, so add a check using larger spatial blocks. Save a held-out area set before tuning, use grouped validation within training data, and record split definitions and seeds. Check positive-class counts in each fold before selecting the number of folds. The public file cannot support a person-level split across repeat applications.

Evaluate Brier score or log loss, calibration, precision-recall performance, and ROC-AUC. Accuracy alone is a poor target when denials are a minority. Report performance by geography and sufficiently sized groups where categories and sample support are clear. Model coefficients and feature importance describe fitted associations; contemporary conditions may themselves lie along historical pathways, so adding them does not isolate a total historical effect.

A tree-based comparison is an optional final experiment. A useful result can be a well-evaluated small model or no improvement from historical features. Do not turn model output into a borrower score or a lender ranking in the public interface.

## Checks to implement with the analysis

- A small synthetic example verifies which outcomes enter the denominator.
- Filters reconcile at every stage, including exempt and missing categories.
- Counts reconcile across county, tract, and unlocated records; zero denominators stay missing.
- Identifier joins preserve row counts and reject unexpected duplicate keys.
- Spatial grade shares and coverage stay within their defined bounds.
- Map rates match the summary table for selected tracts, including low-count and no-data cases.
- Training and evaluation groups do not overlap, and predictors exclude outcome information.

These checks belong with the relevant code as it is written. They do not require a large test framework before the first CSV exercise.


## Current map presentation

The lending map now has a field-guide overview, a map before longer explanatory sections on mobile, and a full-width searchable tract table with explicit display states. `build_map.py` retains the same validated joined geography and threshold. The embedded `lending_map.js` moves the existing Folium element into its layout slot, restores the same bounds and filters table rows independently of external library availability. The map uses tract geometry without street tiles after the previous tile provider returned blocked images during checking. Leaflet libraries still load from the internet. These presentation changes add no historical overlay, new cohort, causal finding or valuation model.
