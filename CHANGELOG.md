# Changes

## Unreleased

- Added and verified twelve scenarios and fifteen actual native Open/Save dialog actions per headed Windows Chromium/Edge channel: cancellation, Unicode file paths, imports/rejections, completed JSON/ZIP saves and exact-byte packet checks. See [native results](docs/native-windows-dialogs.md). Normal app dependencies are unchanged.

- Added and verified fourteen scenarios in each Windows Chromium/Edge browser: actual notes-file imports, completed JSON/ZIP downloads, extracted links and packet/note preservation. Observed versions and native-dialog limits are recorded in the [browser guide](docs/windows-browser-checks.md).
- Fixed invalid UTF-8 file imports being accepted after permissive text decoding replaced bad bytes. Newly prepared editors now reject them while preserving current notes.

## 0.1.0-beta.1 — local beta candidate

First tagged source candidate for the local Milwaukee property-evidence workflow. Its release gates and verification record are in [the beta checklist](docs/beta-checklist.md) and [release status](docs/release-status.md).

Included:

- Interactive parcel map with address/exact-ID search, nearby browsing, a persistent selected-home label/halo and protected preview/selection.
- Checked property facts, explicit annual physical comparisons, scoped historical cards and recorded location/condition review questions.
- Frozen reports, a local notes editor, explicit JSON notes import, evidence summaries and portable ZIPs with exact source-report copies and manifests.
- Immutable source versions/change audits, bounded map caching/recovery and optional publisher/local state-price checks.
- Separate state-price imports/operator-assisted monthly downloading, dated national mortgage context and a reproducible 2024 HMDA lending branch.
- Windows exclusive loopback-port ownership, so a second instance cannot share the running app's port.
- 272 automated tests across 36 modules, including actual loopback HTTP download integration and the documented startup command.

Known limits: native Windows browser/file-picker and completed-save checks remain unobserved; Windows CI verifies code separately. Monthly/operator-assisted data acquisition is not a complete unattended live-sales feed. Current neighborhood mortgage quotes, broader reviewed histories, valuation research and public deployment remain future work. The app makes no fair-value estimate or individual discrimination finding.

Data, reports, notes and environments are excluded from the source tag. Each computer needs its own local data. See [the Windows quickstart](docs/quickstart.md).
