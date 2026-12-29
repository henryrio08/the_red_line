# Release status and remaining work

Updated December 28, 2026.

The local property-evidence workflow is implemented: address search, exact parcel selection, separate annual sales, sourced historical coverage, transparent physical comparisons, map preparation, recorded-fact review, notes, frozen evidence packets, immutable updates and national-rate context. The HMDA lending map remains reproducible separately. The [local app guide](local-app.md) is the quickest route to using the software, and the [learning guide](learning-guide.md) explains the code.

## Checked now

| Capability | Evidence | Limit |
| --- | --- | --- |
| Notes validation and download | Shared Python/browser corpus, transfer failure/race checks, actual saved Chrome JSON through packet export | A native-picker selection has not completed through the available automation surfaces. UTF-8 decoder/repeated-import unit checks are not native-picker proof. |
| Local address-to-packet workflow | Mac browser search, exact selection, 2025/2026 context, editor/packet generation and saved-report/map preparation | Each computer needs its own ignored source snapshots. Windows browser interaction is separate from Windows code tests. |
| Source revisions | Verified immutable snapshots, full comparison audit and failed-acquisition preservation | API row changes are not authenticated transfer corrections or a real-time sales feed. |
| National mortgage benchmark | Original official source, publication date, parsed labeled values and cache/structure/failure tests | U.S. weekly context, with no current neighborhood or borrower quotes inferred. |
| Periodic checks | Opt-in worker, independent failure/status handling and lock/stop/interval tests | Runs while the server is running; old reports and packets remain frozen. Active annual sales resource is pinned to 2026. |
| Daily conveyance watch | Owner-free selected snapshot, frozen date profile, exact parcel revisions, real browser filter/refresh and 159,950-row reconciliation | Latest-per-parcel observations have no price, instrument identity or market-sale verification; month precision only. |
| Code verification | 173 local tests across 26 modules; Linux and Windows CI passed at the transfer-watch checkpoint | CI/native-browser outcomes must be observed separately. |

## External source/access work

[Wisconsin DOR's RETR overview](https://www.revenue.wi.gov/Pages/RETR/Home.aspx) links public property search and historical downloads. Its [2026 system announcement](https://www.revenue.wi.gov/Pages/SLF/COTVC-News/2026-01-26.aspx) describes real-time extracts and improved public search. However, the [web-services documentation](https://www.revenue.wi.gov/Pages/Developers/RETR-WebServices-Instructions.aspx) requires software providers to request access and meet approval criteria. A filing/retrieval service is not assumed to be an unrestricted public polling API. The linked public search/download pages returned a cookies-required screen in both read-only source research and an isolated in-app browser. No browser privacy settings were changed, no filing/payment action was attempted, and no provider-access request or outreach was sent.

A complete priced-event integration still needs a verified permitted read/export route, stable event/amendment identity, event/recording/publication times, parcel formatting, sample coverage and repeatable lag checks. The city annual resources remain the priced-sales route. A separate [daily latest-conveyance watch](live-transfers.md) now reads dates/types from MPROP with checked snapshots and revision audits. Neither source justifies a claim that every home sale appears immediately.

Freddie Mac's [PMMS page and methodology](https://www.freddiemac.com/pmms) support the implemented national benchmark. A current neighborhood quote feed still requires a tested provider with product/borrower assumptions, geography, sample coverage and reuse terms. Historical HMDA rates support the implemented separate labeled retrospective analysis; they are not a current quote substitute. No paid provider or account was selected.

## Remaining code and review milestones

1. Complete the native picker check in a browser/dialog environment that allows actual file selection, including valid/repeated/rejected imports and preservation choices. Do not change application claims based only on the automation bridge failure.
2. Expand verified archival excerpts and practical packet review with attributable evidence. Actual condition remains unverified until supporting observations are supplied; no inspection was invented.
3. The first historical local-rate table is now implemented for a fixed 2024 product with explicit missing/exempt/zero counts and low-count suppression. Review its interpretation before broadening product groups or adding a map; see [the method](historical-local-rates.md).
4. Add Census context, historical tract overlays and any lending-model work only with their recorded methods, uncertainty and sensitivity checks. They remain analytical extensions rather than blockers to using the property-evidence workflow.
5. Prepare public deployment after choosing its audience, host, data storage/update process and notes privacy behavior. The current loopback development server is intentionally not exposed publicly. No hosting provider, billable service or public data publication was configured.
6. Treat valuation modeling as optional research: define the target, compare transparent baselines, use time/geographic holdouts, report uncertainty/group errors, and obtain domain review before presenting individual fair-value claims. Physically similar observed sale prices alone do not identify an amount of discrimination removed.

The broad project remains in development. The local release is a concrete checkpoint, and the remaining work is recorded rather than declared complete through a narrower definition of the user's original vision.

## Final December 28 verification

The expanded 155-test suite passed on both Windows and Linux in [GitHub run 52394064385](https://github.com/henryrio08/the_red_line/actions/runs/52394064385) for code checkpoint `776b3bd`. A clean `git archive` extraction also passed all 155 tests and exposed the expected missing-data/empty-library states without ignored files or credentials. The pre-refresh browser-generated packet still matches every manifest entry and the exact original report bytes after later refresh/rebuild operations. All 108 top-level Python functions and 30 Python methods are present in the learning inventory, and local documentation links/fences were checked.

## Resumed notes check

The native picker still did not deliver an import to the handed-off editor. The alternative paste path is now implemented and browser-verified in both the editor and packet app: guarded preservation/replacement, repeated imports, wrong-context/malformed rejection, Unicode/plain-text handling, an actual saved download and exact matching packet/manifest bytes. A selected file and a pasted copy remain explicitly distinguished. The local suite is now 156 tests with five optional Node-backed methods. Native picker selection remains the separate unresolved integration check; the text path no longer requires that dialog to import or export notes.


## Historical rate extension

The local suite now passes 165 tests across twenty-five modules. A defined 2024 product group is summarized by reported tract with means/medians, counts, suppressed low-count cells, exact raw input identity and an immutable aggregate audit. Source rows, first exclusions and county/tract/unlocated counts reconcile. It does not report current local quotes, infer parcel tracts or export application rows. Browser checks covered a displayed tract, a low-count tract, no-match filtering and contained mobile table scrolling. [The method](historical-local-rates.md) records the official coding sources and reference calculation.

The historical-rate code checkpoint also passed all 165 tests on both Windows and Linux in [GitHub run 52411432944](https://github.com/henryrio08/the_red_line/actions/runs/52411432944). The browser's aggregate audit link was rebuilt and verified: exported bytes match the checked derived summary, source/first-exclusion totals reconcile, and all 191 low-count means/medians remain absent. The code inventory and local documentation links were checked again after this extension.


## Daily transfer extension verification

The new daily MPROP selection checked 159,950 current parcels, with accepted observations through December 2026. The acquisition's frozen UTC cutoff was December 29 (still December 28 locally); 156,195 dates were accepted, 3,752 missing, two unsupported non-midnight timestamps and one future date. A real browser refresh reconciled zero additions/removals/revisions and 159,950 unchanged parcels. The page passed exact-parcel/empty/future-exclusion filters and a contained 390-pixel layout. All three earlier app report pairs still verified afterward. [The complete source and precision record](live-transfers.md) explains why this is not a priced live-sale feed.

All 173 isolated tests passed locally and the transfer-watch code passed Windows and Linux in [GitHub run 52413775749](https://github.com/henryrio08/the_red_line/actions/runs/52413775749), commit `195cc90`. This includes the expanded worker source list and future-cutoff checks. Source data, original dictionary PDF, temporary page renderings and generated audits remain local/ignored. The code inventory is 118 Python functions and 33 methods, fourteen app helpers, seven notes helpers and seventeen notes-editor methods.
