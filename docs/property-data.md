# City property and sales sources

Source reconnaissance: December 23, 2026. These are City of Milwaukee sources, not coverage of every municipality in Milwaukee County. Keep them separate from the county-wide 2024 lending cohort.

## Access and reuse

The official [MPROP catalog API](https://data.milwaukee.gov/api/3/action/package_show?id=mprop) and [sales catalog API](https://data.milwaukee.gov/api/3/action/package_show?id=property-sales-data) both identify the license as Creative Commons Attribution (`cc-by`). Neither catalog specifies a license version. Retain the publisher, catalog/resource links, and stated license in outputs.

The bulk-download links currently redirect to storage URLs that return HTTP 403 in this environment. The catalog's public CKAN `datastore_search` endpoint works and reports both selected resources as containing all records of their source files. Use this documented public read route with explicit fields, ordered pages, and completeness checks. Do not treat an access failure as an empty dataset.

| Source | Resource ID | Observed API total | Catalog resource last modified |
| --- | --- | --- | --- |
| MPROP | `0a2c7f31-cd15-4151-8222-09dd57d5f16d` | 159,950 | December 22, 2026 |
| Valid arm's-length sales, 2024 | `01651dab-2be7-40c6-a9d6-31254fe02e29` | 5,690 | September 17, 2025 |

The totals were confirmed by complete checked acquisitions on December 23, 2026. Start with 2024 sales to learn the data consistently; it is a historical source, not a current sale-alert feed. The newer reporting years are now independently validated and selectable, as described below.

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

## Full reference snapshot checks

The acquisition saved all 159,950 selected MPROP records and 5,690 selected sales rows. These are selected-field API exports, not copies of every column of the bulk CSV. Audit files preserve exact checksums and source metadata locally.

- MPROP has 159,950 distinct taxkeys and no repeated parcel keys. Assessment year is 2026 for 159,556 records and 2025 for 394; the report therefore displays each record's year rather than assuming it from retrieval time.
- The sales file has 5,583 distinct parcel keys. There are 107 parcels with more than one sales row. Keep source rows separately; a property identifier is not a unique sale-event identifier.
- 5,685 sales rows match a current MPROP taxkey; five do not. Do not drop those five from the raw sales snapshot or interpret a failed match as no sale. Parcel changes need separate investigation.
- All observed sale dates parse as month/day/year and range from January 2 through December 31, 2024. All observed sale prices parse as positive numbers. The resource includes residential, condominium, commercial, large apartment, exempt, and manufacturing records; it is not a residential comparison cohort.
- Eleven sales rows are flagged as sold as vacant land. Comparisons will need explicit eligibility rules rather than treating all rows as equivalent homes.
- Ten `FinishedSqft` entries are nonnumeric and one is zero. There are 378 zero lot-size entries. Retain those as unresolved data-quality cases before computing price per square foot or matching homes.
- MPROP has 398 missing lot areas and 394 missing assessment classes. Many structural fields contain zeroes despite having no blank cells; nonblank is not proof of a measured value.

The source catalog marked the property resource modified December 22, 2026; the 2024 sales resource was modified September 17, 2025. Retrieval dates are recorded independently. Full acquisition, cache verification, exact parcel lookup, and a real two-sale report were exercised on the development Mac. Windows commands are documented; execution on the user's other computer remains their local step.

## Newer annual resources

The original table and matching counts above document the 2024 baseline. Pinned 2025 and 2026 sources are now supported separately; see [newer-sales notes](newer-sales.md) for IDs, verified totals, schema changes and date coverage. The 2025 snapshot contains 5,577 rows and the 2026 snapshot 3,870. Newer vacancy flags use a different raw field and binary codes; raw values stay unchanged. The 2026 file is partial and includes one future-dated source entry, retained in its audit but excluded from events/comparison eligibility using the frozen retrieval date. There is no automatic refresh service.

## Review field limits

A December 23 inspection of the live schema found no property coordinates or verified maintenance/interior-condition field. Use the separately audited exact parcel service for approximate location distances. The dictionary marks legacy violation/raze fields unmaintained; they cannot substitute for condition evidence. Sale/current year/unit/bedroom/bath fields can expose disagreements without explaining them. See [location and condition notes](location-condition.md) for method, missingness, source dates and review questions.
