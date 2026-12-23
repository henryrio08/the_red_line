# Newer sales periods

Source checks: December 23, 2026. The official [city sales catalog API](https://data.milwaukee.gov/api/3/action/package_show?id=property-sales-data) identifies separate 2024, 2025, and 2026 valid-sales resources. Its [Assessor data page](https://city.milwaukee.gov/assessor/data) describes annual sales downloads. These are published recorded-sales files, not a live closing feed.

| Period | Pinned resource | API rows initially reported | Resource last modified |
| --- | --- | --- | --- |
| 2024 | `01651dab-2be7-40c6-a9d6-31254fe02e29` | 5,690 | September 17, 2025 |
| 2025 | `1f2dbf65-3ff9-49a2-a9ef-eb0b6c503017` | 5,577 | December 4, 2026 |
| 2026 | `f4b2cf5c-8a7d-4299-bc3b-b2d976c80fc5` | 3,870 | December 4, 2026 |

All three catalog entries mark their public datastore as containing all records of the source file and state Creative Commons Attribution without a version. Completeness of a datastore copy does not establish completeness of real-world transactions. Each acquisition must still check the exact schema, row count, dates, and source metadata.

## Schema adapter

2024 uses `SoldAsVacantLand` with `N`/`Y`. The 2025 and 2026 files instead expose `SoldasVacantFlag` with text codes `0`/`1`. Download and retain the actual source column for each period. The explicit adapter interprets the binary flag as `0` = not sold as vacant and `1` = sold as vacant. It preserves the raw field/code in the selected records and audit. Unknown codes remain unknown and are excluded from the nonvacant comparison cohort; they must never be treated as a false/No value through Python truthiness.

The selected physical, address, price, and date fields otherwise exist with text types in all three inspected API schemas. Newer files include literal `NULL` text in some fields; this is not a measured zero. Use field-level parsing and missing-value labels rather than replacing it with numeric data.

## Period and freshness contract

Keep periods separate. Users select a verified sales year, and the source, comparison rule version, report headings, JSON keys, and output filename must agree. Preserve the original 2024 baseline and do not fall back to a cached older year if the chosen year is missing.

Record the earliest/latest observed sale dates and all twelve monthly row counts. Label the 2026 resource as a current-year published file whose coverage may be partial. Even a past-year release can be revised or incomplete. A latest observed date is not a promise that all transfers before it are present, and file modification/retrieval dates are different from sale dates.

Validate every recorded date against the selected resource year and snapshot retrieval date. Keep immutable source snapshots. A schema/date/source failure must preserve the previous completed snapshot and report. More recent records still do not establish sale-date condition or an unbiased/current estimate of property value.
