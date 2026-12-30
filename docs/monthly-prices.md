# Public monthly DOR prices

Implemented and checked December 29, 2026, America/Chicago. The [official historical tool](https://tap.revenue.wi.gov/RETRHistoric) is a verified public browser route to statewide monthly XML. No vendor credential was needed for the checked download. A streaming importer now selects whole returns containing a Milwaukee City parcel. An optional browser helper is implemented; its full live command run remains a separate verification step. It requires the operator to decide whether to accept DOR's agreement each session.

## Use a downloaded monthly XML on Windows

From the project folder, update the regular dependencies and start the app:

```powershell
git pull --ff-only
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe src\serve.py --state-price-inbox "$env:USERPROFILE\Downloads" --check-updates-hours 24
```

Keep that terminal open. In the public historical tool, review the agreement, choose **XML Report** and click the desired month under its year. XML preserves all parcels; DOR warns that CSV can show only one. Wait for a completed `.xml` file, not `.crdownload`, then use a second terminal:

```powershell
.\.venv\Scripts\python.exe src\import_retr_monthly.py --input "$env:USERPROFILE\Downloads\RETRHistoricalReport202611.xml" --month 202611
```

Use your actual file and recording month. The command checks that every return's recording date belongs to that completed month; it does not require the conveyance date to match. The ordinary small-report importer/watcher still has its original 20 MiB bound and filename family. Do not rename a large monthly file to force it through that path.

The running intake worker seeds the newly checked selected snapshot into accumulated history. Wait for the app's source/group counts to update before importing another month. An existing accumulated history is preferred over a current manual selection; without this worker, a new selection does not automatically extend that history. For an isolated experiment use the monthly command's `--output-dir PATH`, keeping invented data outside the real app history.

## Optional browser-assisted download

Install the optional requirements once:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-retr-browser.txt
.\.venv\Scripts\python.exe src\download_retr_monthly.py --browser msedge --month 202611
```

This uses an already installed Microsoft Edge. Choose `--browser chrome` for installed Chrome. It opens a fresh visible browser at the historical tool. Read the agreement and decide whether to accept it there. After the historical controls appear, the helper selects/verifies XML, requests the selected month, checks the completed file and imports the city selection. It handles **one month per run**. It waits up to five minutes for the operator, thirty seconds for a download event and ten minutes to save the file. Progress messages identify the request, transfer, validation and completed import. Ctrl+C cancels.

The helper retains the validated original XML and `acquisition.json` in a new ignored `data/raw/retr_monthly/` directory for that acquisition. The audit records exact original hash/size, request/completion timestamps and checked monthly counts. It does not store browser tokens or profiles. These raw archives contain source party information and stay local; the app's selected JSON omits party/mailing/agent/financing fields. The first research download remains in Downloads because it was acquired through the browser tool, not this new command.

Missing year/month controls, an unexpected filename, an unconfirmed XML choice, unsafe/invalid source data or a failed transfer stop the helper. Invalid staged files do not publish a selection. A valid archive is retained if a subsequent selected-data publication fails, so the import command can retry it. No existing archive or frozen report is overwritten. This is an operator-assisted tool, not a scheduled unattended feed or automatic acceptance of agreements.

## Import boundaries

The reader validates the entire source before publishing, including returns outside the retained city selection. It checks UTF-8, regular/stable file identity, root/namespace, selected field cardinality, duplicate county/document references and every recording month. DTDs, entities and external references are rejected. Bounds are 128 MiB per file, approximately 2 MiB of stream consumption per return, 200,000 statewide returns, 10,000 selected city returns, depth 64 and five million elements. The browser's temporary transfer storage can exceed the validation bound before a transfer completes; the save wait is time limited.

Each selected return keeps every parcel attached to it, including other municipalities. A whole-return price is never allocated or repeated as a per-parcel amount. Missing property use remains unknown with a review flag, as permitted by DOR's XSD. Prices retain positive/zero/missing/invalid states. Source dates and conditions do not certify market-sale status, fair value, complete coverage or amendment order. No monthly observation automatically enters annual comparison cohorts or changes an old packet.

## Actual November reference

| Check | Observed result |
| --- | --- |
| Filename | `RETRHistoricalReport202611.xml` |
| Size | 74,647,239 bytes |
| SHA-256 | `0747d239f19dcf53e5bbe855d40d2148c5dfe0fa06395cfbe04e81b20d84bbcf` |
| Statewide returns | 16,774 |
| Milwaukee County returns | 1,577 |
| Retained city-containing returns | 899, with 958 nested parcels |
| Selected whole-return prices | 587 positive; 312 explicit zero; none missing/invalid |
| Scope details | 19 multi-parcel returns; three returns with unreported property use |
| Recording window | Every source return recorded in November 2026 |
| Other dates | Conveyance dates span other months/years; they were not rewritten |

The schema downloaded from the historical controls was byte-identical to the earlier public-search XSD: 67,667 bytes, SHA-256 `eaa4c1c12a07d38190df6c2a3efe65197927bddbfc86126d34f48f71d07082d8`. The original bounded importer accepted all selected return structures after the optional-use fix. These counts describe the observed file; no independent completeness or publication-delay guarantee is inferred. December 2026 was inactive in the checked page.

After the real monthly import and app restart, local intake accumulated three source hashes into **900 groups / 900 observations / zero unresolved groups**. November added 898 groups and supported one already observed return. The app displayed 588 positive and 312 zero prices, both date fields and a complete multi-parcel example. Its intake had no pending files/errors. All source XML and selected/history outputs remain local and ignored.

All 215 isolated tests pass across 31 modules, including ten small-import, eight streaming-monthly and six download-flow checks. The live public download, streaming real-file import, local-worker accumulation and browser display were checked separately. The optional Playwright command itself has simulated-download tests and verified live selectors; it has **not** been claimed as a completed real end-to-end Windows or Mac command run. See [the source investigation](dor-downloads.md), [file explanations](file-guide.md) and [learning guide](learning-guide.md).

The final code/guide checkpoint `5f31fb8` passed Windows and Linux in [GitHub run 52660413631](https://github.com/henryrio08/the_red_line/actions/runs/52660413631). The check uses invented inputs and performs no live DOR request or agreement acceptance. Subsequent changes only save this verification result.
