# Finding recent sale prices

Research checkpoint: December 29, 2026, America/Chicago. The app already has annual priced sales and a daily latest-conveyance watch. This investigation asks whether a source can add newer actual prices with a permitted repeatable acquisition route.

## Verified recent-price lookup: city assessments

The [City Assessor's data page](https://city.milwaukee.gov/assessor/data) links both the [official property search](https://assessments.milwaukee.gov/search.asp?clear=1) and the annual open-data sales downloads. The property site identifies Catalis Tax & CAMA as its host and credits the City for the data. The official search was checked in the browser; it includes sale-date and sale-price ranges.

Search performed: sale date from `12/01/2026` through `12/29/2026`, with other filters empty. The single result page displayed thirteen parcels; three had a nonblank displayed price. These are observed query results, not a count of every December sale. Blank price is not zero and is not filled from an assessment or transfer fee.

One manually checked example was parcel `3140706000`. Its [summary](https://assessments.milwaukee.gov/Summary.asp?AccountNumber=172515&Card=1) displayed a source sale date of December 16, 2026, a sale price of $225,000 and legal reference `11651367`. Its [sales-history page](https://assessments.milwaukee.gov/g_sales.asp?AccountNumber=172515&Card=1) showed those same fields and earlier rows, including zero prices. The URL's internal `AccountNumber=172515` is **not** the ten-digit parcel taxkey. Do not substitute one identifier for the other or assume that internal account IDs are permanent transaction IDs.

This is newer priced evidence than the last nonfuture October 25 date in the project's checked 2026 annual sales snapshot. It proves the lookup can show a newer price; it does not establish immediate publication, full market coverage, a recording date, a refresh schedule or an arm’s-length classification. The legal reference is a source string and may cover multiple parcels. Preserve leading zeroes and revisions; do not assume it alone uniquely identifies a per-parcel market sale.

The result/history views contain owner or grantor information. This research record retains no names. An eventual integration should select only necessary parcel/date/price/reference/classification fields and keep missing, explicit zero, invalid and future values distinct.

## Access paths under review

| Candidate | Observed access | Price/freshness evidence | Current decision |
| --- | --- | --- | --- |
| City assessment search/history | Public browser lookup; summary/history links observed | Checked December 16 price, date and legal reference | Useful manual lookup; no verified bulk API, export contract, reuse permission for automated redistribution or update schedule yet |
| [Wisconsin DOR public RETR search](https://tap.revenue.wi.gov/RETRSearch) | Now reaches a disclaimer in the browser, replacing the prior cookie error | Search results/download fields not yet inspected in this checkpoint | User approval requested before clicking Agree; remain outside the agreement until approved |
| [DOR historical RETR download](https://tap.revenue.wi.gov/RETRHistoric) | Linked from the official RETR home | Current export schema/cadence not yet verified | Investigate through its actual public controls, keeping historical versus current data separate |
| [DOR web services](https://www.revenue.wi.gov/Pages/Developers/RETR-WebServices-Instructions.aspx) | Published vendor application/testing path | Recorded-return retrieval is documented, but project access is not granted | No anonymous production API assumed; no credentials requested or account created |
| [City annual sales catalog](https://data.milwaukee.gov/dataset/property-sales-data) | Existing pinned complete CC BY snapshots | 2026 catalog modification remains December 4 in this check | Keep as the checked priced-comparison source; do not relabel annual coverage live |
| [County recorded documents](https://county.milwaukee.gov/EN/Register-of-Deeds/Real-Estate-Records) | Official page links Tapestry and describes a paid Laredo service | Recorded instruments can support verification; a permitted reusable price feed has not been established | No subscription, purchase, outreach or document scraping initiated |

The state disclaimer says the information may be incomplete or out of date, disclaims responsibility for damages, and says it is not intended for detailed, site-specific analysis. Clicking Agree confirms understanding/agreement. The browser confirmation rule requires approval for that acceptance; reaching the screen is not approval. The source's suitability for this app must still be reviewed even after approval to inspect it.

The [January 26 DOR announcement](https://www.revenue.wi.gov/Pages/SLF/COTVC-News/2026-01-26.aspx) describes real-time extracts and improved public search. That describes the state's system; it is not evidence that this project already has access or that each export is complete and immediate. The [February 24 status update](https://www.revenue.wi.gov/Pages/SLF/Assessor-News/2026-02-24.aspx) directs current records to the public MTA search. The [May 11 web-services instructions](https://www.revenue.wi.gov/Pages/Developers/RETR-WebServices-Instructions.aspx) describe provider approval. None of these substitute for inspecting an actual current export.

## Requirements before automatic ingestion

1. Verify the supported public download/API route and its reuse/access conditions; public viewing alone does not establish an automated redistribution contract.
2. Inspect an actual permitted sample and field definitions: jurisdiction, exact parcel formatting, date meanings, reported price versus total real-estate value, document/return identifiers and amendments.
3. Keep multi-parcel transactions explicit. Do not assign a whole-transaction amount to every parcel or treat zero/exempt/gift/family transfers as ordinary market sales.
4. Retain source event/recording/publication/retrieval times separately. Measure observed behavior over repeated acquisitions rather than claiming a publication SLA from a newest date.
5. Version selected raw records, retain corrections/removals, audit duplicate/changed identities and fail safely on schema changes. First acquisition is a baseline.
6. Add a separately labeled source view before changing comparison eligibility or packets. Annual comparison reports remain frozen and reproducible.

The next research steps are the approved state public-search/export inspection and the remaining official GIS schema checks. A working recent-price lookup has been found; a verified live priced-sales feed has not yet been connected.
