# DOR download automation: verified requirements

Checked December 29, 2026, America/Chicago. **A public monthly browser route is now verified**, including a completed November XML download and scoped streaming import. The operator-assisted download helper has completed a full live Mac/Chrome run. Fully unattended downloading remains unimplemented. Read [the Windows workflow and exact verification](monthly-prices.md). The credentialed service below is a separate interface.

## What the documented service actually does

The [official web-services page](https://www.revenue.wi.gov/Pages/Developers/RETR-WebServices-Instructions.aspx), updated May 11, 2026, links the [RETR schema package](https://www.revenue.wi.gov/Documents/RETR-Schema-Package.zip). The package was downloaded successfully without signing in. Its developer guide and retrieval examples were inspected; the relevant PDF pages were also rendered and visually checked.

The guide's sections 2–3 describe separate testing/production credentials, testing access and approval before production. Its sections 4.4–4.5 describe two retrieval operations:

| Operation | Input needed before requesting | Successful result |
| --- | --- | --- |
| `RetrieveRETR` | Receipt number, or county code plus recorded document number | One identified return, potentially unrecorded |
| `RetrieveRETRRecordedOnly` | The same identifier choices | One identified recorded return |

Neither documented retrieval request searches a date range or lists newly recorded returns. The two shipped request examples confirm these identifier choices. **Credentials alone would not supply a new-sale discovery feed.** A permitted source of identifiers or a different documented export operation is still needed. This is a limitation of the inspected documentation, not a claim that DOR has no other service.

The guide documents XML POST requests and an authorization header, but it does not establish this project's credentials or eligibility. No test request was sent to production. No account, vendor application or access request was submitted.

Testing IP requirements must not be confused with production: DOR's later [December 15, 2025 county notice](https://www.revenue.wi.gov/Pages/SLF/COTVC-News/2025-12-15a.aspx) says county production credentials do not require the IP whitelisting used in testing. The project should follow the access details DOR actually supplies for its approved role, rather than generalizing a county notice into project authorization.

## The retrieval XML is a different format

The package's `RetrieveRETR.xsd` identifies release `RETRV2.9`, January 30, 2026. It describes a `RealEstateTransferReturn` root, with recording information separated from document fields. Its document fields include `FormType`, `TransferType` and `GrantorRelationshipType`.

The supported public report instead has `Returns/Return`, with the selected public fields described in [the import guide](retr-prices.md). Its schema is `MTA_RETR_Export.xsd`. The two schemas use the same namespace string; that does **not** make their structures interchangeable. A future approved service client needs its own checked adapter. Renaming a service response to a public report filename would not make it valid input for the existing importer.

No service sample was added to real price history. The project's two existing observations remain public-report observations, not API results.

## Other routes checked

An earlier visit to the [public historical-download entry point](https://tap.revenue.wi.gov/RETRHistoric) stopped at the agreement. The subsequent owner-approved inspection below reached the monthly controls. This public browser route is separate from the credentialed vendor service.

The [August 19, 2026 assessor update](https://www.revenue.wi.gov/Pages/SLF/Assessor-News/2026-08-19.aspx) describes registered PAD access for assigned municipalities. It also warns that PAD omits some transactions, including exempt, gifted and partial-interest transfers. PAD is not established as an available, complete public feed for this project.

## Public monthly controls verified after approval

A subsequent search found [openplaces' documentation for its Wisconsin RETR downloader](https://docs.openplaces.io/en/latest/4_api/openplaces/io/scrapers/US-WI_transaction-widor-2026_scraper/index.html). It describes its own browser workflow: the operator accepts the portal terms, chooses a year and report format, and requests a month. It reports generated downloads rather than a stable file URL, and distinguishes an unpublished-month response from a successful download. This is primary documentation for that project's implementation, not a DOR specification or a successful acquisition by The Red Line. No code from that project was installed or run.

The owner then explicitly approved accepting the historical-page agreement and inspecting the downloads. The official page was inspected directly on December 29. It describes statewide monthly exports and directs users needing county/municipality filters, combined periods or older data to public property search. The page displayed years 2021–2026; January–November 2026 were active links, while December appeared as inactive text. This is observed availability, not a guaranteed publication schedule or proof of a complete monthly event ledger.

Both CSV and XML are offered. The historical page itself warns that CSV shows only one parcel (and one grantor/grantee) per return, while XML can preserve all of them. XML is therefore the format to test for this project's whole-return/complete-parcel model. The page also exposes **View XML Schema** and **View CSV Documentation**.

The XML choice was visibly checked and November 2026 was requested through its actual public link. An initial combined download-observer/action call stalled and the session expired; no completed file was found from that attempt. The session was recovered within the approved inspection and a bounded click without that observer began a real `.crdownload` file. It completed as `RETRHistoricalReport202611.xml`, 74,647,239 bytes. Full-file validation found 16,774 statewide returns, including 899 containing a Milwaukee City parcel. Every recording date was in November; conveyance dates span other periods. The [monthly guide](monthly-prices.md) records exact hash, counts, schema identity and app accumulation. No partial file was treated as valid input.

Observed month links are application navigation fragments. No stable standalone file URL or anonymous remote API has been established from them. The external project's token description remains its claim, not a source contract discovered here. The project does not automatically accept agreements for future runs or other users.

The historical XML uses the same public-report structure and checked XSD as the earlier public-search exports. Three city returns exposed a schema-optional property-use field, now retained as unknown with a review flag. A separate bounded streaming importer handles the larger statewide file and retains complete city-containing returns. The ordinary small-report watcher keeps its original filename family and 20 MiB limit. Historical CSV's parcel limitation was verified on the actual page, not assumed from the external lead.

## Concrete next step

The public route now supplies a real response without vendor credentials. `src/download_retr_monthly.py` uses the observed browser controls after the operator reaches the historical page; it never clicks Agree or replays a stored session. It validates one completed month, retains a checked original/archive audit and imports the selected city data. Download failures stop explicitly rather than retrying agreement acceptance. `src/import_retr_monthly.py` also works directly on a completed file. Neither command uses guessed endpoints or document-number enumeration.

A full end-to-end run of the optional command has now completed in installed Chrome on the development Mac, separately from the earlier browser-tool download. The archived original hash, monthly counts, selected import and replay behavior were verified. Windows/Edge browser interaction remains a separate platform check. No `.env` or vendor credential is needed for this public operator-assisted path. Fully unattended scheduling, future agreement decisions, amendment ordering and measured publisher coverage remain distinct work.

## Identity of the inspected package

These hashes identify the bytes inspected, not every future file at the same URL. The temporary package, extracted source files and PDF renderings were not committed. The ZIP contains no project credentials.

| Artifact | SHA-256 |
| --- | --- |
| `RETR-Schema-Package.zip` — 812,563 bytes | `1d57452658936d0fa9ca4496247966d944c09148e2f115fcf95fbca9d2d3284e` |
| `RETR Web Services - Developer's Guide.pdf` | `9393a0f9b2c9d28ca057da63a73cab02b8e3eeaec9aeab29e01a77d596ce7584` |
| `XML Schemas/RetrieveRETR.xsd` | `021b45a16cd202835ba0210088fea429666115edf60acc795053403f1447bc53` |

The guide is dated June 2025; the retrieval schema is dated January 2026. Preserve those distinct dates rather than assigning the web page's update date to every package component.
