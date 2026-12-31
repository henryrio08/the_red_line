# Release status and remaining work

Updated December 29, 2026.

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
| Imported state prices | Actual public-search and monthly XML/schema, checked selected projections, separate app view, both source dates and multi-parcel tests | Selected local observations; no verified amendment ledger or market-sale certification. |
| Automatic local price intake | Real exported files accumulated automatically; isolated no-reload arrival/error/recovery/conflict browser checks | State downloading is separate; this is not a fully unattended live feed. |
| Public monthly DOR route | Actual November download, full-file validation, 899 city returns and real accumulation into 900 observed groups | Monthly delayed observations, not a live feed; December was inactive when checked. |
| Optional browser downloader | Full live Mac/Chrome command, original archive/hash, city import and replay verified; six simulated failure-flow tests | Operator agreement decision required; Windows/Edge browser interaction remains separate. |
| Code verification | 220 local tests across 31 modules; lending-map checkpoint passed Windows and Linux CI | CI does not establish the optional helper's live browser run or native-picker behavior. |

## External source/access work

[Wisconsin DOR's RETR overview](https://www.revenue.wi.gov/Pages/RETR/Home.aspx) links public property search and historical downloads. Earlier browser attempts encountered a cookie error; the December 29 public search succeeded after explicit user approval to accept its disclaimer. Actual XML reports and the public export schema were downloaded. A separate importer/view now preserves reported prices and complete parcel scope without party names. [The source findings](sale-price-sources.md) record the selection counts and checked date disagreement. The [web-services documentation](https://www.revenue.wi.gov/Pages/Developers/RETR-WebServices-Instructions.aspx) still requires provider authorization; this manual public route does not establish anonymous API access. No privacy settings, filing/payment actions, provider-access request or outreach were involved.

A complete automatic priced-event integration still needs a permitted repeatable acquisition contract, stable event/amendment identity, source-time meanings, sample coverage and observed publication behavior. The city annual resources remain the priced-comparison route; manual [state XML imports](retr-prices.md) now provide a separate selected current-price view. The [daily latest-conveyance watch](live-transfers.md) reads MPROP dates/types. None of these establishes that every home sale appears immediately or that a reported amount is a verified arm’s-length parcel price.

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


## December 29 reported-price source verification

DOR's public search is now a verified manual acquisition route. The December recording query returned 947 records; two selected single-return XML reports and the public XSD were inspected. One genuine December reported price includes a government-transfer exemption; a matching city/state $225,000 record has conflicting source dates. Those distinctions remain explicit rather than being turned into automatic price or freshness claims. [The import method](retr-prices.md) records selected fields, XML/date/amount bounds, immutable snapshot semantics, whole-return prices and amendment limitations.

All 184 isolated tests pass locally across twenty-seven modules. The importer checkpoint passed [GitHub run 52601937727](https://github.com/henryrio08/the_red_line/actions/runs/52601937727), commit `f208242`. Real browser checks then displayed the imported December return, both dates, fee-exemption flag and complete selected-audit link; document filtering and no-match clearing passed. At 390 pixels the page stayed 390 pixels wide and the 980-pixel price table scrolled inside its 324-pixel container. No app console warnings/errors were captured. The selected JSON omits party/mailing/financing sections; all three existing app report pairs still verified. The new scope does not establish a Windows native-browser result.

The final app/import code and learning-guide checkpoint passed all 184 checks on both Windows and Linux in [GitHub run 52603196882](https://github.com/henryrio08/the_red_line/actions/runs/52603196882), commit `e559d76`. All 237 local documentation links resolve, and every source function/method is present in the learning inventory. Subsequent changes only save this verification record.

## Automatic local price intake checkpoint

The app now watches an explicitly configured local report folder, validates stable public XML files, accumulates checked observations and refreshes the price view without manual import/reload. It preserves overlaps, omissions and unresolved source variants, with no newest-file winner. The real history contains the two previously verified source exports as two groups/two observations, without conflicts or copied party/mailing/financing sections. All three earlier frozen report pairs still verify.

An isolated synthetic browser workflow automatically displayed a newly arrived valid report while retaining checked rows despite another malformed file. Fixing that input cleared the error and introduced an explicitly unresolved conflicting amount; both variants remained visible. No page reload, refresh button or import command was used. The 390-pixel page contained its 980-pixel table within a 324-pixel scroll region, with no captured console errors/warnings. Invented records never entered the real price history. [The setup/method record](automatic-prices.md) distinguishes local automation from the remaining remote acquisition contract.

All 200 tests passed locally across twenty-nine modules. The intake/app code checkpoint passed both Windows/Linux jobs in [GitHub run 52643310638](https://github.com/henryrio08/the_red_line/actions/runs/52643310638), commit `d79566c`. Subsequent status refinements also passed all 200 local checks. The complete learning inventory covers 134 source functions, 38 class methods and sixteen app helpers, with notes-editor counts unchanged.

The final status/guide checkpoint also passed both Windows/Linux jobs in [GitHub run 52644342442](https://github.com/henryrio08/the_red_line/actions/runs/52644342442), commit `2839f7a`. All 249 local documentation links resolve and every source function/method is inventoried. The real app is running with fifteen-second local intake and daily publisher checks; the isolated synthetic server was stopped. Remote state downloading remains separate. Only this verification record changed afterward.

## DOR download investigation checkpoint

The [download requirements](dor-downloads.md) now identify the exact remaining source gap. The documented credentialed service retrieves one already identified return; its response format is different from public-report XML. A new visit to historical downloads stopped at the agreement. Registered PAD access and its exclusions were checked against DOR's August update. No sale report, production service call, new agreement acceptance, registration or outreach occurred in this checkpoint. Application behavior and the two saved real public-report observations were unchanged. This documentation work does not complete automatic remote acquisition.

Documentation verification passed: all 259 local links across 25 Markdown files resolve, fenced code blocks are paired, the three recorded package/component hashes match the inspected bytes, and the diff passes whitespace checks. No application code changed; the earlier 200-test code checkpoint is retained as earlier evidence rather than claimed as a new run.

## Public monthly acquisition and import checkpoint

After explicit owner approval, the public historical controls and an actual November XML download were verified. The 74,647,239-byte file contains 16,774 statewide returns, with 1,577 county returns and 899 city-containing returns/958 nested parcels. All recording dates match November; conveyance dates retain their other periods. The source XSD matches the earlier public export exactly. Three schema-optional missing property-use fields now remain unknown with review flags. [The monthly guide](monthly-prices.md) saves the exact source identity, Windows commands, streaming bounds and verification limits.

The real app was restarted with the prior intake/daily-check settings. Its selected monthly snapshot seeded accumulated history, retaining the prior December return and overlapping November observation: 900 groups/900 observations from three sources, zero unresolved groups, 588 positive and 312 zero prices, no pending files/errors. Browser display and the complete multi-parcel example were checked, with no captured console warnings/errors. The original raw XML/schema stay in Downloads; selected snapshots/history remain ignored. No old comparison cohort or packet was rewritten.

All 215 local tests pass. Eight monthly-reader and six fake-browser download-flow checks cover source/file/publication failures. The optional helper has not been run as a real end-to-end command; the live acquisition was through the browser tool. It requires a fresh operator agreement decision, handles one completed month per run and does not provide unattended scheduling. Source function inventory is 142 top-level Python functions (including async) and 40 class methods; app/notes helper counts are unchanged.

Final local verification also resolved all 269 documentation links across 26 Markdown files, checked paired code fences and complete source-symbol coverage, confirmed the November hash/counts and all three missing-use review flags in accumulated history, and verified all three earlier frozen app report pairs. Raw archives and selected/history outputs are ignored by Git. Whitespace checks passed.

The final monthly code/guide checkpoint, `5f31fb8`, passed both Windows and Linux jobs in [GitHub run 52660413631](https://github.com/henryrio08/the_red_line/actions/runs/52660413631). This includes the one-month refinement, pinned XML dependency, isolated download-flow checks and script syntax. Only this verification record and its guide references changed afterward. The optional helper's actual browser command remains a separate integration check; CI runs no live DOR request or agreement acceptance.

## Live downloader, consolidated guide and design checkpoint

The actual optional command has now completed a full live run in installed Chrome on the development Mac after the operator accepted DOR's agreement. It downloaded the November XML, validated/archived the original and acquisition audit, rechecked those bytes, published the 899-return/958-parcel selection and exited successfully. The archive's 74,647,239-byte source hash matches the earlier reference exactly. Its request-to-completion interval was about fifty seconds; original request/completion timestamps and source counts are saved in [the monthly guide](monthly-prices.md). Replay left history at three sources/900 groups/900 observations without conflicts or artificial duplicates, and all three earlier frozen report pairs still verify.

A previous live attempt exceeded the old five-minute save limit without publishing. The revised helper permits ten minutes, reports its phases and gives a useful timeout error. All 215 local tests pass; the updated code and visual layout passed Windows/Linux CI in [GitHub run 52664688411](https://github.com/henryrio08/the_red_line/actions/runs/52664688411), commit `04df254`. The actual Windows/Edge browser path remains distinct from that code result and the verified Mac run.

The app now has a civic field-guide layout with a serif masthead, ruled sections, red margin, chapter navigation and a keyboard skip link. All 51 original IDs and 24 controls were preserved. Desktop and 390-pixel browser checks covered search, chapter links, a complete multi-parcel price row, contained 980-pixel table scrolling and no captured warnings/errors. Frozen output templates/reports are not redesigned by the app CSS.

[The whole-project breakdown](project-breakdown.md) is the main connected reading path. It groups the source files, explains data meanings and traces a feature, with a safe modification exercise and glossary. The detailed inventory remains available as a reference; older terminal-only/no-notes/manual-only claims were corrected. Raw source archives and generated data remain ignored and local.

Final documentation checks resolved 291 local links across 27 Markdown files, paired code fences and all 142 function/40 method inventory entries. The consolidated guide is 3,556 words. The successful live archive/hash/count and replay checks, three frozen report-pair checks, 215 local tests and observed Windows/Linux CI results are separate pieces of evidence. The app remains running with local intake and daily publisher checks; the completed downloader's isolated browser closed normally.


## Report-flow and readability polish

The field-guide layout retains its paper palette, serif headings, ruled records and red margin. Secondary text and tables are easier to read, controls have at least 44-pixel targets, and narrow screens use a two-column chapter index. The open report now follows search directly, with its own chapter shortcut and focused heading. Matching parcels identify the submitted query, clear before another request and fold when a report opens. The current chapter follows scrolling without taking keyboard focus. Each wide table has a named keyboard scroll region.

Selected or pasted packet notes now prevent a different report from silently replacing the current workspace. The first focused choice keeps the current report; switching explicitly clears temporary inputs. Reopening the same frozen report preserves notes and prepared links. New builds can already be saved before this display choice; canceling does not delete a built report. The notes textarea is disabled with other controls during a request.

All 216 isolated tests pass, including the new invented-DOM workflow checks. Mac browser verification covered cancel/confirm and same-report draft preservation, heading focus, the current-report shortcut, a 548-match address search, result folding and the multi-parcel document 11654698 with its unchanged whole-return price. No packet was built from the invented draft. The page fit 1280-, 390- and 320-pixel viewports without page overflow. At 390 pixels, arrow-key focus scrolled the 980-pixel price table inside its 354-pixel region. Chapter targets measured at least 44 pixels tall. No captured browser warnings/errors were present, and the temporary viewport override was reset. Windows native-browser and file-picker results remain separate.

Documentation checks resolved all 292 local links across 27 Markdown files and matched all 142 source functions, 40 methods and 18 app helpers to the learning inventory. All 54 pre-polish app IDs remain present. All three saved report pairs still verify; the checked state history remains at three sources/900 groups/900 observations with no unresolved groups. Raw data, generated outputs and notes remain ignored.

The completed report-flow/design checkpoint `8e37560` passed all checks on both Windows and Linux in [GitHub run 52836240151](https://github.com/henryrio08/the_red_line/actions/runs/52836240151). That run includes the new workflow regression and all 216 tests. Subsequent changes only save this observed CI result.


## Property-report and evidence-packet polish

Both generated documents now follow the workspace's field-guide identity. Reports have a seven-part index, skip link, focused section destinations, readable facts and sources, and physical differences before deeper location review. Packets have six chapter links, distinct cover/source dates and six labeled fact/difference pairs per comparison. Named table regions support keyboard access; the documents remain self-contained without new scripts or dependencies.

Property-report disclosures reuse the same already-escaped evidence in a normal screen disclosure and a static print section. The print stylesheet shows the static version, retaining repeat sales, raw record checks and complete selection accounting without changing the reader's disclosure state. The packet remains static. Print layouts wrap source tables, preserve citations and supporting filenames, and allow long evidence to span pages. Generated-markup checks verify print-content equivalence; native PDF pagination was not automated in this pass.

All 218 local tests pass. The added checks validate unique section IDs, resolved jumps, named keyboard table regions, identical screen/print detail content, unchanged rendering inputs and the six packet fact/difference pairs. Existing escaping, unavailable/unsupported states, exact original bytes, manifests, extraction and failure preservation still pass. The complete learning inventory has 143 Python functions and 40 methods; app/notes helper counts are unchanged.

Real generation produced a six-comparison 2026 report and full/subset packets. The subset keeps physical rank three and lists all five omissions. Every ZIP file/manifest identity and exact copied original report/audit reconciled. The final report's underlying facts, candidates, source versions, history and review data match the earlier preview exactly. The three original frozen pairs retain their hashes; five checked report pairs are now available. State-price history remains three sources/900 groups/900 observations with zero unresolved groups.

Mac browser checks covered desktop report/packet covers, section navigation and heading focus, expanded comparison checks, mobile layout, subset disclosure and the relative full-report link. The report fit 390- and 320-pixel viewports; the full packet fit 390 pixels and the subset fit both widths. Its 690-pixel source table stayed inside the scroll region. Screen reading showed no print-only duplicate evidence. No captured console warnings/errors appeared. Test tabs with temporary viewport settings were closed, leaving fresh report/packet previews at the default size. Downloaded sources, generated documents and notes remain ignored and local.

Final documentation checks resolved 295 local links across 27 Markdown files, with paired fences and complete 143-function/40-method inventory coverage. The report/packet checkpoint `b3b1e2f` passed all 218 tests and checks on both Windows and Linux in [GitHub run 52839119579](https://github.com/henryrio08/the_red_line/actions/runs/52839119579). Subsequent changes only save this observed verification result.


## Notes-editor writing and guidance polish

Newly generated editors now share the field-guide typography, rules and palette, with five section links, a keyboard skip link and direct writing/import shortcuts. Observation metadata is grouped before its reference and statement. Associated hints and trimmed Unicode character counts provide guidance without truncating text or rerendering an active field. Over-limit text is marked for correction; empty observation/question collections stay explicitly optional. Keeping-work controls distinguish a portable JSON copy from a browser draft. Keep/replace decisions return focus to the visible purpose field.

All 219 local tests pass. A separate richer DOM harness exercises the actual constructor and renderer, preserving the existing transfer/storage/download test doubles. It checks counters, raw text, associated guidance, optional empty states, stable field focus, row renumbering, pending replacements and input immutability. It caught a detached counter initialization during development; rows now join the document before their counter elements are looked up. The source inventory remains 143 Python functions/40 methods and 18 app helpers; the notes script now has seven helpers and 18 methods.

Mac browser checks on a separate invented report covered the grouped fields, emoji/over-limit counts and complete-text preservation, observation/question addition, successful validation, browser draft save/restore, paste preservation/replacement/rejection and focus. The layout contained its fields at 390 and 320 pixels. The writing shortcut was visible around 400 pixels down on the phone layout and focused the purpose heading. No console warnings/errors were captured in the final QA tab. The download event wait stalled; a later ordinary click displayed the download-request message, but no matching new file was found in Downloads. This pass establishes the request only, retaining earlier completed-save and native-picker limits separately.

Temporary QA tabs/viewport overrides were closed, and a clean real-subject editor was left open without invented observations/questions. Its adjacent original report and audit are exact copies, and all five existing report pairs still verify. Invented browser notes stayed in the separate test context; its browser draft was removed through the editor. No real-subject packet or price history was changed by these checks. Sources, generated editors and private notes remain ignored by Git.

Final checks resolved all 298 local documentation links across 27 Markdown files, paired fences, all 143 Python functions/40 methods and seven notes helpers/18 editor methods in the learning inventory. All 28 original editor IDs and every template placeholder remain. Three original report hashes and five checked report pairs verify; price history remains three sources/900 groups/900 observations with zero unresolved groups. The editor checkpoint `e4a9cad` passed all 219 tests and checks on Windows and Linux in [GitHub run 52842831424](https://github.com/henryrio08/the_red_line/actions/runs/52842831424). Subsequent changes only save this observed verification result.


## Lending map polish

The map now uses the civic field-guide layout, with map/table jump links, a mobile map before the longer legend/methods, larger controls, a named scroll region and an explicit table display-status column. Search announces match/no-match counts. The original Folium map is mounted into its page slot after initialization and refitted to the same bounds; a reset restores the county view. Filtering remains usable when external map libraries fail. Street requests returned blocked images during the browser check, so this view uses audited tract geometry without a street basemap.

All 220 local tests pass, including new map-control regression checks and inclusive color-bin cases. Real rendering retains 302 polygons, 174 displayed rates, 121 low-count areas and seven areas without eligible decisions. County totals remain 7,783 decisions/712 denials/9.15%, with 7,782 mapped and one unlocated decision. Browser checks covered the desktop layout, search/no-match/clear, county reset and 390-pixel containment with 302 rendered paths. Generated maps stay ignored. The lending data remains retrospective and descriptive; live data, broader archival research, user review and public deployment remain separate work.

The lending-map checkpoint `91d72fc` passed all 220 tests and checks on Windows and Linux in [GitHub run 52897104263](https://github.com/henryrio08/the_red_line/actions/runs/52897104263). Source inventories and all 299 local documentation links across 27 Markdown files were checked. Subsequent changes save this observed result and correct the README/resume/learning descriptions of the now-removed street basemap.
