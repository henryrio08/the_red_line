# Automatic local sale-price updates

Implemented December 29, 2026, America/Chicago. The app can now detect completed public RETR XML exports, validate them, accumulate source observations and refresh the price view without running an import command or reloading the page. **Downloading new reports from Wisconsin DOR is still a separate acquisition step.** This is automatic local intake, not a fully unattended live-price feed.

## Start on Windows

From the repository folder:

```powershell
git pull --ff-only
.\.venv\Scripts\python.exe src\serve.py --state-price-inbox "$env:USERPROFILE\Downloads" --check-updates-hours 24
```

The default inbox check interval is fifteen seconds. `--state-price-check-seconds 5` selects five seconds for a local check; allowed intervals are 5–300 seconds. A file must have the same identity, size and modification time on two consecutive scans before it is read. The browser checks local intake status every five seconds and reloads the price table when its checked history changes. Neither timer requests anything from DOR. Keep the server running; Ctrl+C stops both workers. This installs no operating-system service or scheduled task.

Use your actual browser download folder if it differs from Downloads. The watcher reads only that folder's top level and original public-report names such as `202612RETRReport.xml` and `202612RETRReport (1).xml`, case-insensitively. The six-digit prefix is **not** treated as certified date coverage. Renamed unrelated files, other XML, partial-download suffixes, subfolders and symlinks are not followed. A dedicated inbox is useful for larger collections. Nothing moves, deletes or modifies your downloads.

An existing checked manual import seeds history automatically. The manual command in [the import guide](retr-prices.md) remains available. Before intake is used, the app shows the original selection; afterward it prefers checked accumulated history, including when the watcher is off. Original manual snapshots stay intact. Use a separate `--retr-dir PATH` when experimenting; history is kept below that folder's `automatic/` directory.

## What an update means

- Exact XML-byte duplicates are recognized across copied files and restarts. Repeated unchanged checks create no new history snapshot.
- Selected source content is compared independently of derived date-status labels and parcel order. Party-only or formatting changes that leave the selected record unchanged can add source evidence without inventing a price revision.
- County/document references group observations. Overlapping partial exports accumulate; an omitted record is retained, not deleted.
- Different selected content under one reference remains as multiple unresolved observed variants. Filename order, file modification time, acquisition order and a newer date do not choose a current winner. All variants display with a review flag.
- Price remains a whole-return amount with the complete nested parcel list. No per-parcel allocation or fair-value correction is created.
- First-observed and history-build times mean local processing. They are not source publication, download or legal recording times. The export's recording/conveyance dates keep their own meanings.
- A new frozen cutoff can reclassify a previously future date without creating a source variant or changing an earlier immutable history. Calendar advancement alone is not a new-sale event.

The observation grouping is not an authenticated transaction or amendment ledger. The public XML does not establish complete revision history. A reference correction that changes the document number may appear as a different group; no unverified cross-reference merge is attempted. “No automatic flags” still does not certify an arm’s-length market sale.

## Files, failures and limits

Owner-free immutable histories and checksum pointers live under ignored `reports/app/state_sales/automatic/` by default. They retain selected values, original XML hashes, source byte counts, local observation times and the current check's change counts. Original owner-bearing XML remains at the input location and is not copied. Older history versions and all existing property reports, notes and packets remain unchanged.

Each public XML remains bounded to 20 MiB, ten thousand returns and the importer’s structure/element limits. The watcher handles at most twenty-five new reads per pass and at most one thousand matching filenames in one configured folder; additional pending reads wait for later scans. It avoids rereading unchanged files in memory and recognizes original hashes again after restart. Per-file status output is bounded to thirty entries with errors first, plus total/pending/error counts. This is local-project storage rather than an unbounded city-wide event service.

A changing file waits for another stable check. Invalid or incomplete XML stays an error until its file changes; other valid reports proceed. Byte checks before, during and after reading catch interrupted writes. A failed publication preserves the earlier pointer and retries. Corrupt/missing saved-history pointers stop extension rather than silently dropping history or falling back to a different selection. The app shows errors and retains the last completed evidence. Deleting a source file clears its file-status entry but does not remove saved observations.

The worker shares the existing app build lock with report creation and publisher refreshes, but its timer is independent. The read-only `/api/state-price-intake` route cannot enable a watcher, choose a filesystem path or trigger remote downloading. No new dependency, key or `.env` setting is needed.

## Verified behavior

All 200 local tests pass across twenty-nine modules. New tests cover stable-file detection, restarts, overlap/replay, partial exports, changed/invalid files, conflicts, privacy projection, symlinks/unrelated-file exclusion, bounded work, failed publication, damaged pointers, cutoff advancement and shutdown. Existing manual import/report tests still pass.

The real app automatically accumulated both previously verified public exports into two groups/two observations from two distinct source hashes, with no unresolved groups. No new state download or agreement acceptance occurred. The complete selected history omits party/mailing/financing sections; all three older app report pairs still verify.

An isolated synthetic browser check proved updates **without a page reload, manual-import command or refresh button**. It grew from one group/observation to two when a valid file arrived, displayed an error for a malformed report while retaining both checked rows, then recovered when that file became valid. A conflicting amount produced three observations in two groups, retaining both values under one unresolved group. At a 390-pixel viewport the page remained 390 pixels wide and the 980-pixel table scrolled within its 324-pixel container. No browser console warnings/errors were captured. Invented records stayed in the isolated temporary app, outside the real history.

The final code/guide checkpoint passed all 200 tests on Windows and Linux in [GitHub run 52644342442](https://github.com/henryrio08/the_red_line/actions/runs/52644342442), commit `2839f7a`. All 249 local documentation links resolve and every source function/method is inventoried. The real app was left running with a fifteen-second intake interval, zero pending files/errors and both verified source observations. The isolated test server was stopped.

## Remaining remote acquisition work

The [public monthly workflow](monthly-prices.md) now provides a verified historical XML download, a separate streaming importer and an optional operator-assisted browser helper. The real monthly selection was accumulated by this worker: three source hashes now support 900 groups/observations, without unresolved groups. Large monthly files are not read through the small-report filename/20 MiB path; the monthly command publishes a checked city selection that this worker seeds. Keep intake running and wait for each selection to be accumulated before importing a different month. The worker's `remote_downloads: false` remains accurate: remote browser acquisition is a separate command requiring the operator's agreement decision.

The credentialed [DOR web services](https://www.revenue.wi.gov/Pages/Developers/RETR-WebServices-Instructions.aspx) are a separate interface from public monthly downloads. Their documented retrieval takes an already known identifier and uses a different response format. This public monthly workflow needs no invented anonymous API or vendor credential.

Fully unattended remote updates remain unimplemented. The optional helper waits for the operator to reach the historical controls and stops on failure; it does not accept future agreements or install a scheduled service. Its full live Mac/Chrome command run is now verified; Windows browser interaction remains separate. Publication and amendment behavior remain explicit; incomplete revision identity is retained as unresolved observations rather than silently resolved. [Source research](sale-price-sources.md) records the actual export/schema checks and city/state date disagreement.
