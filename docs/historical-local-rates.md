# Historical local mortgage rates

Implemented December 28, 2026. This view summarizes reported 2024 mortgage interest rates by Milwaukee County census tract. It is separate from the current national PMMS benchmark, the denial-rate cohort and property comparison prices. It supplies no current neighborhood or individual borrower quote.

## Product and record definition

Start with the existing audited 2024 Milwaukee County home-purchase decisions: principal residence, first lien, site-built, one to four units, closed-end, non-reverse and non-business. Then require:

| Field | Accepted value | Meaning in this view |
| --- | --- | --- |
| `action_taken` | `1` | Origination; denied/unaccepted applications do not enter these averages. |
| `loan_type` | `1` | Conventional. |
| `conforming_loan_limit` | `C` | Reported conforming status. |
| `total_units` | `1` | One unit. |
| `loan_term` | `360` | Thirty-year term in months. |
| `intro_rate_period` | `NA` | Fixed-rate reporting pattern for this originated closed-end group. |
| `negative_amortization` | `2` | Affirmatively reported no. |
| `interest_only_payment` | `2` | Affirmatively reported no. |
| `balloon_payment` | `2` | Affirmatively reported no. |
| `other_nonamortizing_features` | `2` | Affirmatively reported no. |

The [public HMDA field definitions](https://ffiec.cfpb.gov/documentation/publications/loan-level-datasets/lar-data-fields/) define the action, product, term and interest-rate fields. The [CFPB 2024 reporting reference chart](https://files.consumerfinance.gov/f/documents/cfpb_reportable-hmda-data_regulatory-and-reporting-overview-reference-chart_2024-10.pdf) identifies `NA` introductory period for fixed-rate loans. Exempt/unknown product fields are excluded with their first failed filter and raw product value recorded; they are not interpreted as affirmative eligibility. This uses reported records, not an independent review of loan contracts.

Record counts are not unique borrower, household or property counts. The group is conditional on origination and is narrower than the existing denial denominator. Results are not borrower-risk/fees/points adjusted. Origination timing, lender mix, loan amounts and borrower circumstances can differ across areas, so a rate difference alone does not establish discrimination or a neighborhood quote.

## Rates, counts and geography

`interest_rate` is a percentage, not APR or `rate_spread`. Means and medians are calculated per reported record without loan-balance weighting. Zero is a genuine reported value. Empty text, `NA`, `Exempt`, and invalid/nonfinite values remain separate count categories. The project applies an explicit quality range of 0–100 percent; that is a project check, not a claimed official reporting constraint.

The default display minimum is twenty reported numeric rates per area. Below that count, both mean and median are absent from the summary JSON and UI. Zero reported rates is distinct from a numerical zero rate. The threshold is a working display/stability choice, not a confidence guarantee or privacy rule. Displayed percentages are rounded to three decimal places for reproducibility; those digits do not describe uncertainty.

Reported tract IDs receive the existing ASCII/county syntax checks. County totals include separately accounted unlocated records. Tract totals plus unlocated counts reconcile to the county for both product records and reported rates. These are reported 2020 census tracts, not named neighborhoods; no parcel-to-tract assignment is inferred from a street address. Absence from the observed table does not establish a lack of borrowing in an area.

## Reference calculation

The existing local 2024 file has 31,163 source records and the baseline retains 7,783 decisions. The additional product selection retains 4,380 records, all with numeric reported rates in this download. These span 287 reported tracts with no unlocated product records. At the minimum of twenty, 96 tract estimates display and 191 are low-count.

The county mean is **6.705%** and median **6.625%** for this specific 2024 group. They are not current rates and should not be treated as an adjusted benchmark for another product, year or borrower. Source query/retrieval notes remain in [the data README](../data/README.md); each output additionally records the exact raw-file checksum, definitions, first exclusions, rate-state counts, display threshold and generation time.

## Commands and app use

On Windows, after saving the local HMDA input:

```powershell
.\.venv\Scripts\python.exe src\local_mortgage_rates.py
```

Or run the local app and choose `Build 2024 local-rate summary`. Filter reported tract IDs in the historical section. The interface shows at most twenty matching rows and exposes the full aggregate audit after an app build. National current-week context remains in its own section. Neither rate section changes a frozen property report or evidence packet.

CLI options include `--input PATH`, `--output-dir PATH` and `--minimum N`. The default versioned summaries live under ignored `data/processed/local_mortgage_rates/`. A complete summary and checksum pointer are published only after source checks/count reconciliation finish. Reading a cache verifies its bytes, fixed product identity and still-matching raw input. If the raw file changes, the app labels the old summary invalid until explicitly rebuilt; it never relabels an old result as new. The app's audit copy is byte-identical and stays under ignored `reports/app/historical_rates/`.

## Verification

Eight pipeline tests use synthetic records to check each denominator/product issue, reported zero versus missing/exempt/NA, threshold boundaries, unlocated reconciliation, immutable publication, failed-read/source-change preservation, corrupted bytes and exclusion of individual-level fields. Service checks cover missing input, fixed-year enforcement, exact aggregate audit copies and stale-source refusal.

The real browser view was built from the local data, then checked with a 21-record displayed tract, a five-record suppressed tract, and a no-match filter. At 390 pixels, the page had no horizontal overflow; the wide table scrolled inside its own container. No captured warnings/errors were reported. These checks establish rendering and accounting, not causal effects or current quote coverage.
