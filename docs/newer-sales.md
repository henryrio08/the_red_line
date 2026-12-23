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

Validate every recorded date against the selected resource year. Invalid or out-of-year dates reject a refresh. Dates after snapshot retrieval are retained in a separate anomaly audit and excluded from recorded-event displays and comparison eligibility. The cutoff is frozen to the snapshot retrieval date; an old anomaly does not become accepted merely as the clock advances. Keep immutable source snapshots. A schema/date/source failure must preserve the previous completed snapshot and report. More recent records still do not establish sale-date condition or an unbiased/current estimate of property value.

## Full snapshot checks

The December 23 acquisitions contain 5,577 rows / 5,498 distinct parcels for 2025 and 3,870 rows / 3,841 parcels for 2026. The 2025 observed dates run January 1–December 31. The 2026 nonfuture dates run January 2–October 25. There are no November rows; the sole December row is source row 459, dated December 30, after retrieval. It remains in the raw snapshot and `future_dated_rows`, but must not enter event displays or eligible comparisons. This is an observed source anomaly, not evidence that the transfer occurred on another date.

Raw vacancy counts are 5,561 `0` / 16 `1` in 2025 and 3,858 `0` / 12 `1` in 2026; neither contains an unknown flag. Both contain literal missing-value strings in physical fields. Full monthly counts, raw flag counts, missing-value counts, and observed/nonfuture date endpoints accompany each snapshot. Older immutable snapshots receive a profile computed from their verified CSV at load time; their saved audit files are not rewritten.

## Run on Windows

From the repository folder, after pulling and installing requirements:

```powershell
.\.venv\Scripts\python.exe src\download_properties.py mprop
.\.venv\Scripts\python.exe src\download_properties.py sales_2025
.\.venv\Scripts\python.exe src\download_properties.py sales_2026
.\.venv\Scripts\python.exe src\property_lookup.py --taxkey "0730430000" --sales-year 2026
Start-Process .\reports\property_0730430000_sales_2026.html
```

Change `--sales-year` to 2025 for that file. Omitting the option retains the 2024 baseline and requires its own snapshot. Downloads reuse verified caches; use `--refresh` explicitly to acquire a new version. Sources, data and reports remain local; there is no scheduler or automatic live feed.

Report JSON is now format version 2: `sales` contains the selected parcel's nonfuture source events; `sales_period` identifies the year and full coverage/anomaly profile; `sources.sales_2025` or `sources.sales_2026` records the corresponding source audit. The original fixed `sales_2024` event-array key is removed, including for regenerated 2024 reports. `comparison_homes` records its own selected year, annual method and frozen cutoff. The raw future entry remains in the source snapshot and the profile retains its identity rather than silently correcting its date.
