# Finding recent sale prices

Research checkpoint: December 29, 2026, America/Chicago. The app already has annual priced sales and a daily latest-conveyance watch. This investigation asks whether a source can add newer actual prices with a permitted repeatable acquisition route.

## Verified recent-price lookup: city assessments

The [City Assessor's data page](https://city.milwaukee.gov/assessor/data) links both the [official property search](https://assessments.milwaukee.gov/search.asp?clear=1) and the annual open-data sales downloads. The property site identifies Catalis Tax & CAMA as its host and credits the City for the data. The official search was checked in the browser; it includes sale-date and sale-price ranges.

Search performed: sale date from `12/01/2026` through `12/29/2026`, with other filters empty. The single result page displayed thirteen parcels; three had a nonblank displayed price. These are observed query results, not a count of every December sale. Blank price is not zero and is not filled from an assessment or transfer fee.

One manually checked example was parcel `3140706000`. Its [summary](https://assessments.milwaukee.gov/Summary.asp?AccountNumber=172515&Card=1) displayed a source sale date of December 16, 2026, a sale price of $225,000 and legal reference `11651367`. Its [sales-history page](https://assessments.milwaukee.gov/g_sales.asp?AccountNumber=172515&Card=1) showed those same fields and earlier rows, including zero prices. The URL's internal `AccountNumber=172515` is **not** the ten-digit parcel taxkey. Do not substitute one identifier for the other or assume that internal account IDs are permanent transaction IDs.

This city-labeled date is later than the last nonfuture October 25 date in the project's checked 2026 annual sales snapshot. A subsequent state check of the same legal reference found the same price but a different conveyance date: October 27, recorded November 12. Preserve this discrepancy; do not silently choose the newer date or infer when either publisher updated its record. The legal reference is a source string and may cover multiple parcels. Preserve leading zeroes and revisions; do not assume it alone uniquely identifies a per-parcel market sale.

The result/history views contain owner or grantor information. This research record retains no names. An eventual integration should select only necessary parcel/date/price/reference/classification fields and keep missing, explicit zero, invalid and future values distinct.

## Access paths under review

| Candidate | Observed access | Price/freshness evidence | Current decision |
| --- | --- | --- | --- |
| City assessment search/history | Public browser lookup; summary/history links observed | Checked December 16 price, date and legal reference | Useful manual lookup; no verified bulk API, export contract, reuse permission for automated redistribution or update schedule yet |
| [Wisconsin DOR public RETR search](https://tap.revenue.wi.gov/RETRSearch) | Public search inspected after user-approved disclaimer acceptance | 947 returns for the checked December recording window; actual XML price/date/parcel exports verified | Supported manual XML acquisition and local import; automatic API access remains unverified |
| [DOR historical RETR download](https://tap.revenue.wi.gov/RETRHistoric) | Monthly controls inspected after explicit approval; November XML actually downloaded | 16,774 statewide returns, including 899 city-containing returns; recording month checked and public XSD matched | Streaming import implemented; optional operator-assisted helper has simulated tests, with its real command run still to be checked |
| [DOR web services](https://www.revenue.wi.gov/Pages/Developers/RETR-WebServices-Instructions.aspx) | Official developer package downloaded and inspected; project access not granted | Retrieval uses a known receipt or county/document reference, with one return in response | No documented date-window discovery operation; service XML needs a separate adapter |
| [City annual sales catalog](https://data.milwaukee.gov/dataset/property-sales-data) | Existing pinned complete CC BY snapshots | 2026 catalog modification remains December 4 in this check | Keep as the checked priced-comparison source; do not relabel annual coverage live |
| [County recorded documents](https://county.milwaukee.gov/EN/Register-of-Deeds/Real-Estate-Records) | Official page links Tapestry and describes a paid Laredo service | Recorded instruments can support verification; a permitted reusable price feed has not been established | No subscription, purchase, outreach or document scraping initiated |

The state disclaimer says the information may be incomplete or out of date, disclaims responsibility for damages, and says it is not intended for detailed, site-specific analysis. The user explicitly approved accepting it on December 29, and it was accepted for this inspection. That permission does not establish any broader redistribution or API-access contract. Keep the source caution visible in research use.

The [January 26 DOR announcement](https://www.revenue.wi.gov/Pages/SLF/COTVC-News/2026-01-26.aspx) describes real-time extracts and improved public search. That describes the state's system; it is not evidence that this project already has access or that each export is complete and immediate. The [February 24 status update](https://www.revenue.wi.gov/Pages/SLF/Assessor-News/2026-02-24.aspx) directs current records to the public MTA search. The [May 11 web-services instructions](https://www.revenue.wi.gov/Pages/Developers/RETR-WebServices-Instructions.aspx) describe provider approval. None of these substitute for inspecting an actual current export.

## Requirements before automatic ingestion

1. Verify the supported public download/API route and its reuse/access conditions; public viewing alone does not establish an automated redistribution contract.
2. Inspect an actual permitted sample and field definitions: jurisdiction, exact parcel formatting, date meanings, reported price versus total real-estate value, document/return identifiers and amendments.
3. Keep multi-parcel transactions explicit. Do not assign a whole-transaction amount to every parcel or treat zero/exempt/gift/family transfers as ordinary market sales.
4. Retain source event/recording/publication/retrieval times separately. Measure observed behavior over repeated acquisitions rather than claiming a publication SLA from a newest date.
5. Version selected raw records, retain corrections/removals, audit duplicate/changed identities and fail safely on schema changes. First acquisition is a baseline.
6. Add a separately labeled source view before changing comparison eligibility or packets. Annual comparison reports remain frozen and reproducible.

## State export verified after approval

The public search used Milwaukee County, Milwaukee City and **recording** dates December 1–29, 2026. It reported 947 returns on ten pages. This is the website's query count, not a count of arm’s-length home sales. The results list does not show prices directly; opening a parcel shows a return with separate conveyance/recording dates, price, exemption and relationship/interest fields. The detail also has version navigation and associated-return information; the checked XML files do not include that version history, so the importer cannot claim to resolve amendments.

Selecting a return and choosing **Generate Report** offers CSV or XML. The dialog warns that CSV can show only one parcel per return, while XML can preserve every parcel. XML is the supported route for the project's import. The actual public export schema, `MTA_RETR_Export.xsd`, was downloaded through **View XML Schema**. Its target namespace is `http://www.w3.org/2001/XMLSchema`, its date pattern is month-day-year, and its DOR county code `40` means Milwaukee; this is not Census FIPS `55079`. The checked Milwaukee City parcels carry municipality code `251`.

Two single-return XML downloads were found on disk and parsed after the browser's download-event observer timed out. A timeout was not treated as a failed server export. Document `11660089` reports a $70,000 sale conveyed December 18 and recorded December 21, with fee exemption `2` (the detail labels this a government-agency transfer). This is a real newer **reported price**, with a condition that prevents assuming it is an ordinary comparable market sale. Document `11651367` matches the city's $225,000 price while exposing the date discrepancy above. Source amounts are stored as `Fee/SalePrice` separately from `Fee/EstimatedValue`; the latter must never fill a missing price. No fee-derived estimate is used.

The full MPROP GIS layer provides conveyance date/type/fee, with no sale-price field. The checked Granicus parcel layer also lacks a sale price. The assessor GIS layer has only object/neighborhood/residential-land/geometric fields, not a priced transaction feed. These are inspected candidates, not an exhaustive claim about every municipal GIS service. The city open-data search still points to the existing annual sales resources.

`src/import_retr.py` now imports the observed public XML format into a separate immutable owner-free selected snapshot. This is a working path for manually acquired current state prices; it is not an unattended live feed. Read [the import guide](retr-prices.md) for scope, limits and Windows commands. Automatic access and amendment/version completeness still require separate verification.


## Automatic-processing boundary

Automatic local intake is implemented in [the watcher/history workflow](automatic-prices.md). It processes completed public XML files without a manual import command and keeps overlapping or conflicting observations. A fresh visit to the public historical-download entry point again presented the agreement; no repeated acceptance was automated. Current published web-service instructions still require provider authorization. A supported unattended acquisition contract remains necessary for automatic new state downloads. Existing annual city-source checks continue separately.

The subsequent [developer-package investigation](dor-downloads.md) establishes a more precise gap: the documented retrieval service looks up an already identified return; it does not document new-return discovery by date. Its response schema differs from the supported public export. The investigation records official source links, inspected package hashes, registered PAD limits and the concrete evidence needed before building an acquisition client. This narrows the next step without claiming that no other DOR interface exists.

The later approved historical inspection established a separate public monthly route. Its XML preserves complete parcel groups and matches the public-search XSD; its CSV has the same one-parcel limitation. The actual November file was fully checked and imported, with original-byte identity and scoped counts saved. [The monthly guide](monthly-prices.md) distinguishes the successful browser-tool acquisition/import/app verification from the new optional helper's simulated tests and remaining live command check. Monthly recording dates are not a live event clock, and neither source completeness nor amendment order is certified.
