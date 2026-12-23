# City property and sales sources

Source reconnaissance: December 23, 2026. These are City of Milwaukee sources, not coverage of every municipality in Milwaukee County. Keep them separate from the county-wide 2024 lending cohort.

## Access and reuse

The official [MPROP catalog API](https://data.milwaukee.gov/api/3/action/package_show?id=mprop) and [sales catalog API](https://data.milwaukee.gov/api/3/action/package_show?id=property-sales-data) both identify the license as Creative Commons Attribution (`cc-by`). Neither catalog specifies a license version. Retain the publisher, catalog/resource links, and stated license in outputs.

The bulk-download links currently redirect to storage URLs that return HTTP 403 in this environment. The catalog's public CKAN `datastore_search` endpoint works and reports both selected resources as containing all records of their source files. Use this documented public read route with explicit fields, ordered pages, and completeness checks. Do not treat an access failure as an empty dataset.

| Source | Resource ID | Observed API total | Catalog resource last modified |
| --- | --- | --- | --- |
| MPROP | `0a2c7f31-cd15-4151-8222-09dd57d5f16d` | 159,950 | December 22, 2026 |
| Valid arm's-length sales, 2024 | `01651dab-2be7-40c6-a9d6-31254fe02e29` | 5,690 | September 17, 2025 |

These totals were initially returned with sample queries, not a completed ingestion. The downloader audit will record the actual checked snapshot counts. Start with 2024 sales to learn the data consistently; it is a historical source, not a current sale-alert feed. The sales catalog also lists newer reporting years, whose records and schema need validation before selection.

The catalog labels MPROP daily and sales yearly. The city's [Assessor data page](https://city.milwaukee.gov/assessor/data) describes annual sales downloads. Neither source establishes a guaranteed delay between a closing and its appearance. Catalog modification, assessment year, sale date, and our retrieval time must remain separate.

## Dictionary and field contract

The catalog-linked PDF also failed to download locally. The city's separately hosted [MPROP dictionary](https://city.milwaukee.gov/ImageLibrary/Public/GIS/MMDocumentation/MPROP_Documentation.pdf) was readable through web extraction. Its legacy aliases differ from current API names. The live API schema, rather than guessed aliases, determines query fields. Some descriptions may lag current operations.

- MPROP `TAXKEY` identifies a property with ten digits. Sales uses lowercase `taxkey`. Preserve identifiers as text and verify their observed format before matching; never convert them through floating point.
- Address components include low/high house numbers, a suffix, street direction, street name, and street type. Keep number ranges visible instead of inventing one address.
- `YR_ASSMT` supplies the assessment year. `C_A_TOTAL` is the recorded assessment, not a mortgage appraisal, sale price, or our estimate.
- The dictionary describes `BLDG_AREA` and `LOT_AREA` in square feet. It identifies residential limitations for several structural fields. Missing and zero entries require context rather than automatic interpretation as measured facts.
- The sales schema has `FinishedSqft`, `Sale_date`, `Sale_price`, `PropType`, and separate full/half bathroom fields. Preserve its original values until units, parsing, and comparability are checked. MPROP building area and sales finished area must not be assumed identical.
- The dictionary identifies `GEO_TRACT` as a 2010-vintage field. Do not join it directly to our 2020 tract map without establishing the geography and a valid conversion.
- MPROP conveyance information is not a complete sale history. The valid-sales resource is a selected set of transactions; absence from it does not establish that no transfer occurred.

## First implementation scope

Acquire only property identifiers, site-address components, assessment information, and selected physical characteristics, plus the sales fields needed for historical lookup. Owner names and owner mailing addresses are not needed for this feature. Public reports should contain only the selected property facts and source information.

Keep immutable local snapshots with checksums, exact resource IDs, field lists, reported row counts, source dates, and retrieval dates. Reject incomplete pages, schema changes, repeated API row IDs, and changing source metadata during acquisition. API pagination is not a transactional database snapshot; these checks reduce mixing risk but cannot prove no unannounced concurrent edit occurred.

Before comparisons or automated refresh: audit full-file missing values, parcel-key uniqueness, repeated sale events, matching coverage, dates, transaction selection, and differences between physical fields. No valuation model or automated update claim follows from a successful download alone.
