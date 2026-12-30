# DOR download automation: verified requirements

Checked December 29, 2026, America/Chicago. **Automatic downloading of new sale reports is not implemented.** The existing [local intake](automatic-prices.md) starts after a public XML report reaches the configured folder. This investigation identifies what is still missing before a remote downloader can supply that folder.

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

The [public historical-download entry point](https://tap.revenue.wi.gov/RETRHistoric) opened in the browser but presented the agreement again before the download controls. No new acceptance or download occurred in this investigation. Its current file formats, available periods and repeatable download mechanism remain unverified. The earlier approved public-search inspection remains the basis for the working [manual XML workflow](retr-prices.md).

The [August 19, 2026 assessor update](https://www.revenue.wi.gov/Pages/SLF/Assessor-News/2026-08-19.aspx) describes registered PAD access for assigned municipalities. It also warns that PAD omits some transactions, including exempt, gifted and partial-interest transfers. PAD is not established as an available, complete public feed for this project.

## Concrete next step

Continue when there is evidence of either a repeatable public export route that can be used without unattended agreement acceptance, or DOR-approved access with a documented way to find the requested returns. Capture the actual operation, allowed selection, access requirements and a real response. Do not substitute guessed URLs, document-number enumeration or a replayed browser session.

Then implement a bounded acquisition client with timeouts, backoff and atomic file publication. Record remote acquisition time separately from recording/conveyance dates and local intake time. Validate the actual response format before publishing selected data; keep the previous checked history on failure. Verify overlapping windows, interrupted downloads and resumption with fixtures and an authorized real acquisition. Preserve unresolved observations when the source cannot establish amendment order; a downloader must not invent a current winner or complete coverage.

There is no downloader command, new dependency or `.env` setting to configure yet. No unsupported client was added merely to make this milestone appear complete. The usable path remains: acquire a public XML report, save it to the configured inbox, and let local intake validate and display it.

## Identity of the inspected package

These hashes identify the bytes inspected, not every future file at the same URL. The temporary package, extracted source files and PDF renderings were not committed. The ZIP contains no project credentials.

| Artifact | SHA-256 |
| --- | --- |
| `RETR-Schema-Package.zip` — 812,563 bytes | `1d57452658936d0fa9ca4496247966d944c09148e2f115fcf95fbca9d2d3284e` |
| `RETR Web Services - Developer's Guide.pdf` | `9393a0f9b2c9d28ca057da63a73cab02b8e3eeaec9aeab29e01a77d596ce7584` |
| `XML Schemas/RetrieveRETR.xsd` | `021b45a16cd202835ba0210088fea429666115edf60acc795053403f1447bc53` |

The guide is dated June 2025; the retrieval schema is dated January 2026. Preserve those distinct dates rather than assigning the web page's update date to every package component.
