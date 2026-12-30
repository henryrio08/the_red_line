# Import current reported prices from Wisconsin RETR

Implemented December 29, 2026. The supported source is a manually generated XML report from [Wisconsin DOR's public property search](https://tap.revenue.wi.gov/RETRSearch), reached through the [official RETR home](https://www.revenue.wi.gov/Pages/RETR/Home.aspx). It supplies current reported transaction amounts without requiring this project to invent an anonymous vendor API. This is a manual import, not an unattended live feed or a public-data redistribution license.

## Download through the public controls

1. Open the official public search and review its disclaimer. Each user must decide whether to accept it. The project owner approved this research inspection on December 29; the app does not accept agreements for other users.
2. Choose **County and Municipality**, Milwaukee County and Milwaukee City. Set an explicit **recording-date** window, or use a known county document number. Conveyance dates can differ from recording dates.
3. Inspect the result count and select the returns you intend to retain. **Generate Report** offers CSV/XML. Choose **XML Report** because the site's CSV description warns it can show only one parcel per return; XML preserves all parcels. No CSV adapter is implemented.
4. Keep the original download locally. Use **View XML Schema** to obtain the public export schema if reviewing the format. This is the public report schema, not the separate vendor submission/retrieval filing package.

The current export uses the unusual namespace `http://www.w3.org/2001/XMLSchema`, root `Returns`, repeated `Return` groups, and dates in `MM-DD-YYYY` form. Actual downloads and `MTA_RETR_Export.xsd` were checked. The importer checks selected structure/field cardinality; it is not a full XSD validator and does not load any remote schema.

## Windows import

From the repository folder with your Python environment installed:

```powershell
.\.venv\Scripts\python.exe src\import_retr.py --input "$env:USERPROFILE\Downloads\202612RETRReport.xml" --scope "Milwaukee City; recorded Dec 1-29, 2026; selected returns only"
```

Use the actual filename and describe your actual selection. The description is recorded as an importer declaration, not verified completeness. The original XML's date window/download time are not encoded as a trusted acquisition manifest. Import time is recorded as import time; it is not silently presented as source publication or download time.

Each successful import creates a separate immutable selected JSON under ignored `reports/app/state_sales/` and moves its checksum pointer. Previous imports stay intact. A new selection replaces the **current view**, not earlier evidence; imports are not automatically merged or treated as incremental new-sale notifications. `--output-dir PATH` selects a separate experiment folder. Use the app's matching data path when experimenting with a different folder.

Start the app and find **Recent reported sale prices**. Choose **Read imported prices** after an import; filter by county document number, address text or normalized parcel digits. At most twenty matching city returns with usable nonfuture dates display. Each row keeps all parcels and its whole-return amount, shows both dates and exposes source codes/review flags. The full owner-free selected audit is linked. Re-reading the panel makes no state request. To use an alternate import folder, start the server with `--retr-dir PATH`; a folder outside app outputs is readable through this view but gets no arbitrary-file audit link.

The source file is read with a 20 MiB limit and is not modified or copied. Selected snapshots omit all grantor/grantee names, mailing addresses, agents, preparers, tax-bill recipients and financing. Keep the original owner-bearing XML locally if you need to reproduce the projection. Its exact SHA-256 and byte count are recorded in the selected snapshot. Neither original data nor generated JSON is committed.

## Price, scope and review rules

`Fee/SalePrice` is the reported whole-return sale price. `Fee/EstimatedValue` is retained separately by its XML name; the checked detail labels this amount **Value subject to fee**, not a fair-value appraisal. Missing, explicit zero, positive and unsupported amounts remain distinct. No assessed value, estimated value or transfer fee fills a missing price. Decimal strings preserve cents without binary floating-point rounding.

Complete parcel lists stay nested under their return. A $500,000 return with two parcels remains one whole-return amount; it does not become two $500,000 parcel sales or two invented $250,000 allocations. DOR county code `40` and municipality code `251` identify the observed Milwaukee City scope. County code 40 is not Census FIPS 55079. Other municipalities and raw identifiers remain in a multi-parcel return, but only checked city taxkeys are matched locally.

Dates retain raw values, ISO calendar values and accepted/missing/invalid/future states at the immutable import cutoff. Future or unusable dates stay in the selected audit and are excluded from the default table/filter. A recording date before conveyance gets an explicit review flag. This does not repair either source value.

The selected data keeps raw document/conveyance, relationship, ownership, rights-retained and exemption codes. Partial/unknown parcel extent, multiple parcels, out-of-city scope, nonpositive/unsupported prices and departures from the limited SALE/NONE/FULL/NONE checks produce review flags. **No flags does not establish an arm’s-length sale.** Document type remains a source code for review. No record from this import automatically enters annual comparisons or changes a packet.

Repeated county/document groups, duplicate parcel identities or missing/ambiguous selected fields fail before publication. The detail page has version/associated-return controls that are absent from the checked public export. County/document identity is therefore a source grouping only; no authenticated amendment/transaction ledger is claimed. Review repeated groups rather than dropping one. A failed import preserves the previous pointer and snapshots.

## Checked examples and limits

The public December 1–29 recording search displayed 947 returns, but only two individual returns were exported in the initial verification. One reports a $70,000 December 18 conveyance recorded December 21 with fee exemption 2; the detail identifies a government-agency transfer. A second matches a city assessment price of $225,000 while giving an October 27 conveyance and November 12 recording date; the city labels its date December 16. That disagreement stays documented in [the source research](sale-price-sources.md). It is not resolved by choosing the more recent date.

The verified export XSD checksum is `eaa4c1c12a07d38190df6c2a3efe65197927bddbfc86126d34f48f71d07082d8` (67,667 bytes). The two original single-return XML checksums are `a95951af7a556de4ccde1140bb814e70c3b773d1c9845298772448c3aac83d8e` (3,922 bytes) and `28ec6f56e6adb2aafc1d02b81ea01d109fbe95dbeb105327183488b48be18e1b` (3,806 bytes). These identify local observed exports, not a reusable download URL.

Nine synthetic importer tests cover date/amount states, privacy projection, no price substitution, multi-parcel preservation, duplicate fields/identities, unsafe or oversized XML, immutable failure handling, checksum/path checks and bounded matching. No new package, `.env`, credential, paid subscription, outreach or provider-access request was added. Automatic refresh, complete amendment history, measured publication delay and broader reuse suitability remain separate source work.


## Avoid the manual import command with local intake

The app now supports automatic processing of completed local exports. Start with `--state-price-inbox PATH`; the folder watcher seeds this checked manual data and accumulates later XML observations in a separate `automatic/` history. The app then prefers that checked history, retaining original selections. Overlaps/replays are recognized, missing groups stay present and conflicts remain unresolved. The browser view refreshes automatically when history changes. This does not acquire new reports from DOR. Read [the automatic-intake setup and verification](automatic-prices.md).
