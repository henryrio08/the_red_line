# The Red Line: purpose and product direction

Updated December 28, 2026.

Help Milwaukee residents and community advocates examine housing valuations, understand historical discrimination, and assemble evidence for informed review. The lending map is the foundation; the product's purpose is to make questionable assumptions visible and usable, rather than simply display disparities.

## The central user journey

Start with an address or parcel. Show its recorded physical characteristics, sales history, and source dates. Explain the surrounding area's documented history. Let the user inspect transparent comparisons with physically similar homes, including comparisons beyond the immediate neighborhood. Export the relevant records, selection rules, history, dates, and uncertainty as an evidence packet.

The first audience is a homeowner or community advocate reviewing a valuation. An appraiser or researcher should be able to inspect the same evidence. Sale price, tax assessment, lender appraisal, mortgage amount, mortgage rate, and lending denial rate must remain separate measures with explicit labels.

## Why historical context belongs in the product

The concern is that earlier discrimination can influence present investment and market prices, so using local prices as an unquestioned reference may carry those patterns forward. Research by [Aaronson, Hartley, and Mazumder](https://www.chicagofed.org/publications/working-papers/2017/wp2017-12) studies lasting effects of HOLC maps using historical identification strategies. Our existing map does not reproduce those strategies or establish what caused an individual valuation.

The app should make the assumptions behind comparisons visible. It should not label a price gap as proof of discrimination, infer an applicant's race from an address, or describe a historical grade as a present-day judgment about neighborhood quality.

## Four product capabilities

### Property and recorded-sales watch

Build an address/parcel view with recorded property facts, sale events, and revisions. Preserve source IDs so duplicate transfers and amended records can be reconciled. Distinguish a transfer from an arm's-length market sale; gifts, partial interests, and unusual transactions should not automatically become comparison sales.

Show three separate times where available: when the event occurred, when the source published or recorded it, and when our app retrieved it. "New to the app" does not necessarily mean "sold today." Start with versioned snapshots and a manual refresh command; add automated ingestion after the source's access route, cadence, and reuse conditions are verified. Refreshing more frequently than the publisher does not create more current evidence.

### Sourced area histories

Join the parcel's location to verified historical polygons and show the map year, archival grade, coverage, and a short explanation grounded in linked records. An unmapped location stays unmapped. Where geographic precision or boundaries are uncertain, explain the uncertainty instead of assigning a confident grade.

Begin with deterministic text templates populated from curated facts. Every substantive historical claim needs a source. Local records and scholarship can explain additional policies and neighborhood changes beyond one HOLC map. If language generation is introduced later, it can help phrase supported facts; it must not invent local events or infer why a particular modern valuation occurred.

### Transparent property comparisons

Compare homes using verified property type, floor area, age, lot characteristics, and recorded condition or renovation information where available. Public records do not fully observe interior quality, maintenance, or every relevant attribute. Recorded condition grades themselves need scrutiny and should not be treated as unquestionable objective truth.

Show the comparison properties, transaction dates, physical differences, selection rules, and the effect of changing the geographic comparison area. A local comparison and a broader physically matched comparison can answer different questions; explain which question each answers. Property value also reflects context and amenities, and deciding which factors should influence a benchmark requires a stated purpose.

The first release should offer an auditable comparison range and examples, rather than one number called the "correct" or "fair" price. Training a model on historical sale prices does not automatically remove historical inequity. Omitting race or neighborhood names alone does not establish fairness, because other attributes and the training targets may retain geographic patterns.

A later research model should compare transparent baselines, hold out later sales and geographic areas, report uncertainty and subgroup errors, and distinguish predicting observed prices from estimating a normative counterfactual. Race and historical grade can support auditing and context; the initial property benchmark should not directly increase or decrease a home's estimate using a racial label or HOLC grade. No blanket percentage adjustment should be presented as an amount of discrimination removed.

### Evidence people can use

Export a concise property report containing property facts, comparison examples, historical sources, source dates, assumptions, and uncertainty. Separate factual observations from model estimates and questions for professional review. A report can support asking for clarification or review; it does not determine that a lender, assessor, or appraiser acted unlawfully.

Keep lender-appraisal review and municipal tax-assessment review as distinct workflows. Link current official instructions when those workflows are built. The [Metropolitan Milwaukee Fair Housing Council](https://www.fairhousingwisconsin.com/programs) offers fair housing counseling, investigative services, education, and fair lending programs; it is a relevant resource and potential source of feedback on what evidence would be useful. No outreach has been initiated.

## What the current public data can support

These findings were checked against primary sources on December 22, 2026. Publication cadence and event timing are different.

| Data | Verified source position | Product treatment |
| --- | --- | --- |
| City property records | The official [MPROP catalog metadata](https://data.milwaukee.gov/api/3/action/package_show?id=mprop) labels its update frequency daily. It describes assessment records and notes limited information for properties the city does not assess. | A promising regularly refreshed property layer. Daily dataset updates do not mean daily revaluation or immediate recording of every sale. Verify the dictionary and change behavior before ingestion. |
| City sales history | The official [sales catalog metadata](https://data.milwaukee.gov/api/3/action/package_show?id=property-sales-data) labels frequency yearly and lists year-specific CSVs. The [Assessor's data page](https://city.milwaukee.gov/assessor/data) links annual sales downloads. | Use as a documented historical baseline. Do not advertise it as a confirmed live transaction feed; inspect actual current-year revisions. |
| Wisconsin transfers | [DOR's RETR page](https://www.revenue.wi.gov/Pages/RETR/Home.aspx) offers public property searches and historical downloads. Its [2026 system announcement](https://www.revenue.wi.gov/Pages/SLF/COTVC-News/2026-01-26.aspx) describes real-time extracts and improved public search. | Investigate a permitted, reliable public-read/export route and measure recording/publication lag. Filing web services should not be assumed to be a public-read API. |
| Current mortgage benchmark | [Freddie Mac PMMS](https://www.freddiemac.com/pmms) publishes weekly U.S. averages. | Label it a national weekly benchmark, with the reporting period. It is not a current quote for a Milwaukee neighborhood or an individual borrower. |
| Local historical mortgage outcomes and rates | [Public HMDA fields](https://ffiec.cfpb.gov/documentation/publications/loan-level-datasets/lar-data-fields/) include interest rates. [Dynamic annual datasets](https://ffiec.cfpb.gov/data-publication/dynamic-national-loan-level-dataset) receive weekly late submissions and resubmissions for their reporting year. | Compare appropriately defined historical lending groups with sample counts. Weekly revisions of old reporting years are not live local rate quotes. Separate missing or nonapplicable rates and loan products before summarizing. |

City of Milwaukee property data does not cover every municipality on our county-wide lending map. The UI must make that coverage boundary explicit. County expansion needs additional sources rather than assuming city records cover surrounding communities.

Genuinely current, comparable neighborhood mortgage quotes remain a separate data-access problem. Do not estimate them by relabeling national rates or historical HMDA observations. If a future provider supplies such data, record its geography, product/borrower assumptions, coverage, licensing, and freshness.

## Implementation order

1. Validate the MPROP dictionary and a sales sample: stable parcel IDs, physical fields and units, transaction types, dates, coverage, and permitted refresh route.
2. Build an address/parcel facts view while retaining the audited lending-map baseline.
3. Add historical coverage and short sourced history cards. Curate a small initial set so every statement can be checked.
4. Add transparent physical comparisons and an exportable evidence packet. Make the comparison choices inspectable before introducing a valuation model.
5. Implement a versioned update layer and freshness display at the verified source cadence. Scheduled rebuilds may suffice initially; a database/API can follow when search or refresh requirements justify it.
6. Add the national weekly rate benchmark and carefully labeled historical local rate summaries. Treat a true current neighborhood quote feed as unverified until a suitable source is tested.
7. Evaluate the research valuation benchmark, including uncertainty, temporal/spatial validation, and fairness checks. Review the interpretation with relevant domain expertise before using it as evidence about any individual property.

## Baseline and learning deliverables

The existing lending report remains the analytical baseline. As of December 23, local parcel reports include selected property/sales facts, verified archival intersections, a reviewed D5 excerpt, and city-wide physical comparison candidates with explicit rules and dates. Separate 2024/2025/2026 sales periods now expose source coverage, monthly counts and future anomalies with manual immutable refreshes. The 2026 published file is partial, not a live feed. JSON retains sources, matches, full comparison pools, and row accounting. See [newer-sales notes](newer-sales.md). See [the property audit](property-data.md), [history notes](history-data.md), and [comparison method](comparison-method.md). Displayed comparisons now include approximate parcel-center distances, raw sale/current record checks, source dates, and a printable evidence checklist. Condition remains explicitly unverified; see [review notes](location-condition.md). A focused evidence summary and portable ZIP now validate a frozen report, retain complete original audits, disclose comparison subsets, and separate optional unverified observations from recorded facts; see [packet notes](evidence-packet.md). A local offline notes editor supports dated observations/questions, JSON import/download, explicit browser drafts and context validation while retaining unverified status; see [editor notes](notes-editor.md). The local address workspace now joins these tools, with saved-report reopening, explicit geography preparation, source-row change audits and optional publisher checks while the server runs. A dated Freddie Mac national benchmark and a separately labeled 2024 product-specific tract-rate summary are implemented without implying current neighborhood quotes. Verified real-time transfer ingestion, current local quotes, public hosting and valuation research remain future work. See [the app guide](local-app.md) and [release status](release-status.md).

Keep the [file walkthrough](file-guide.md) current after every file. The [code-learning guide](learning-guide.md) should provide architecture, execution order, a complete function inventory, key Python concepts, reproducible Windows commands, and worked modification examples. At completion of the expanded baseline, update those guides to describe the exact finished code and limitations, not an earlier prototype.
