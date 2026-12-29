# Daily property-transfer watch

Implemented and checked December 28, 2026 (America/Chicago). This adds a regularly refreshed transfer view alongside annual priced sales. It does not establish immediate publication of every home sale.

## Source and meaning

The [City of Milwaukee MPROP catalog](https://data.milwaukee.gov/dataset/mprop) labels its property resource daily. The pinned resource is `0a2c7f31-cd15-4151-8222-09dd57d5f16d`, also used for the separate property-facts selection. The new `conveyances` selection requests `_id`, `TAXKEY`, address parts, `CONVEY_DATE` and `CONVEY_TYPE` only. It omits owner names, mailing addresses, assessed values and transfer fees. Catalog completeness, selected schema, CC BY terms, ordered pagination, counts and before/after metadata are checked by the existing downloader.

The [official MPROP dictionary](https://city.milwaukee.gov/ImageLibrary/Public/GIS/MMDocumentation/MPROP_Documentation.pdf), printed page 8, describes the last conveyance for a property and documents year/month precision. The current API supplies full date strings, mostly midnight timestamps. The watch preserves the raw value but displays only the month; it does not claim a confirmed transaction day or recording date. Appendix D describes methods of conveyance. Some observed codes are absent there, so all codes remain raw and unclassified. Even a deed code alone does not establish an arm’s-length market sale.

This is one current observation per parcel, not a complete transaction history. Multiple parcels can belong to one legal instrument, a parcel can transfer more than once between acquisitions, and taxkeys can change after splits/mergers. No authenticated deed/instrument identity is supplied. An added parcel or revised date/type is a source difference, potentially a correction; it is not a new-sale alert. No sale price is inferred. The existing annual price/physical-comparison cohorts are unchanged.

## Dates, anomalies and refreshes

Only explicit ISO calendar dates or `YYYY-MM-DD 00:00:00` values are accepted. Impossible dates, ambiguous four-digit legacy years, timezone suffixes and non-midnight timestamps remain unsupported rather than being repaired. Empty dates are missing. A date after the acquisition's UTC calendar cutoff is future-dated. These states partition all source rows; future and unsupported observations stay in the original CSV/audit but are excluded from the table. The raw timestamp is a source value, not proof of time precision.

Each snapshot retains its source modification timestamp, retrieval time, exact selected-CSV checksum and frozen cutoff. A current date advancing does not silently change an old snapshot's profile. An explicit refresh creates a new acquisition and change audit. The optional worker rechecks excluded future records when their date arrives, even if catalog modification metadata is unchanged. Other unchanged timestamps avoid full re-downloads; that is a metadata check, not proof that source content was re-read. Daily publication is a catalog label, not a promise that every recent transfer has arrived. No publication-delay statistic is inferred from the newest observation.

The first acquisition is a baseline. Subsequent comparisons match exact parcel taxkeys and ignore `_id` renumbering. Audits retain additions/removals/revisions with full selected before/after values. Old reports, notes and packets remain frozen. Separate property-facts and transfer acquisitions may occur at different times despite sharing an upstream resource.

## Use on Windows

Pull the latest code, start the server, and choose **Refresh transfer source** in **Watch recent property transfers**. Filter the saved acquisition by address text or parcel digits; filtering makes no publisher request. At most twenty accepted observations display, sorted by month newest first and then parcel digits. Same-month rows are not ranked by transaction day. No match clears the old rows. Missing/corrupt sources stay explicit; a saved acquisition more than two days old gets a local-cache notice, not a claim about event lag.

```powershell
git pull --ff-only
.\.venv\Scripts\python.exe src\serve.py --check-updates-hours 24
```

Periodic checks run at startup and then while that local process remains open. Omit the flag for manual refresh only. A terminal-only acquisition also works:

```powershell
.\.venv\Scripts\python.exe src\download_properties.py conveyances
.\.venv\Scripts\python.exe src\download_properties.py conveyances --refresh
```

Each computer downloads its own ignored `data/raw/property_snapshots/conveyances/` cache. App change audits are under ignored `reports/app/updates/`. No API key, `.env`, account or new dependency is required.

## Reference verification

The December 28 local check retrieved the source after midnight UTC on December 29. Source modification was `2026-12-28T10:01:04.048868`. The first selected CSV checksum is `cbffcddc760315237ee8871409a72ae8b26398b349e581752ce08feabac669c7`; snapshot ID is `20261229T000148535471Z`.

| Observed state at frozen UTC cutoff 2026-12-29 | Parcels |
| --- | ---: |
| Accepted dated observations | 156,195 |
| Missing date | 3,752 |
| Unsupported timestamp | 2 |
| Future date | 1 |
| Total | 159,950 |

The two unsupported timestamps contain `01:00:00` rather than midnight. The future value is December 30. Accepted month counts include 981 in September 2026, 857 in October, 96 in November and 5 in December. These are latest-per-current-parcel observations, not total market sales or a completeness measure.

The actual browser refresh saved a second snapshot and reconciled **0 added, 0 removed, 0 revised and 159,950 unchanged** parcels. Browser checks covered an exact parcel with a raw unlisted code, a no-match filter clearing all rows, future-parcel exclusion, a blank filter bounded to twenty rows and the actual change-audit link. At a 390-pixel viewport, the page width remained 390 while the 600-pixel table scrolled inside a 324-pixel container. All three existing app-generated report pairs still verified afterward.

The isolated suite passes 173 tests across twenty-six modules. Synthetic tests check date/precision rules, all-row reconciliation, unknown codes, immutable acquisition/audit tampering, duplicate parcel rejection, source-ID renumbering, bounds, read-only filtering, HTTP queries, failure preservation and worker cutoff advancement. These checks do not establish a new legal transaction or a Windows native-browser result.

For complete priced event ingestion, the remaining source work is a permitted repeatable transaction export with instrument/amendment identity, prices, definitions, coverage and measured publication behavior. [Release status](release-status.md) records the separate Wisconsin DOR access research.
