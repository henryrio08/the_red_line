# Local beta release checklist

This checklist fixes the scope of the first local beta. New features are on hold while these checks are completed. A beta tag identifies a tested source checkpoint; a stable-release claim also needs the personal-desktop and practical-review checks below. The app remains local to your computer.

Start with [the short Windows guide](quickstart.md), then [the complete app guide](local-app.md). Read [the whole-project explanation](project-breakdown.md) when studying the code.

## Included in the local beta

- The main interactive parcel map, conservative address/exact-ID search, nearby browsing, selected-home guidance and independently dated geometry/labels.
- Checked property facts, scoped history cards, physically ranked comparison homes and separate explicit 2024/2025/2026 annual sales sources.
- Frozen reports, notes through the editor or explicit JSON input, saved-report reopening and evidence ZIPs with original files and manifests.
- Missing/invalid sources and geometry failures, bounded map recovery, source revisions and opt-in local update checks.
- Separate imported state-price observations, the optional operator-assisted monthly downloader, national benchmark context and the independently reproducible HMDA branch.

Public hosting, an unattended complete priced-sales feed, current neighborhood mortgage quotes, broader reviewed archival excerpts, Census extensions and valuation modeling remain later work. They are not represented as completed by this local beta.

## Automated acceptance checks

| Check | Evidence | Result |
| --- | --- | --- |
| Empty installation | Real HTTP root/assets, missing sources, empty report library, no silent file creation or automatic updates | Passed locally |
| Documented startup | Real Python command with empty explicit paths, served status, invalid options and occupied-port handling | Passed locally |
| Search and exact selection | Familiar address words, leading-zero/grouped IDs, shared-address ambiguity, bounded labels and unavailable geometry with facts retained | Passed locally |
| Report through packet download | Real HTTP requests and builders, saved-report lookup, frame policy and actual ZIP response bytes | Passed locally |
| Evidence integrity | Every ZIP member/manifest size/hash, exact original report pair and UTF-8/BOM/CRLF notes bytes | Passed locally |
| Failure preservation | Malformed/wrong-context notes, source failures, invalid geometry, stale responses and immutable earlier outputs | Passed locally |
| Full regression suite | 273 tests across 37 modules, including optional Node browser-controller checks | Passed locally and on Windows/Linux CI |
| Source-only package | Clean git archive without ignored data/reports or project environment, using installed dependencies | Passed all 273 tests at `dec758e`; see release status |
| Dependency consistency | `python -m pip check` in the installed project environment | Passed locally |

The real HTTP tests use invented temporary sources on ephemeral loopback ports. They do not make publisher requests, test a native dialog or establish that a browser saved a ZIP. The CLI checks own and stop their server process. CI installs the pinned requirements on Windows and Linux; its results are recorded in [release status](release-status.md).

## Browser and practical review gates

| Gate | Current evidence | Remaining work |
| --- | --- | --- |
| Mac map-to-evidence workflow | Real saved city records plus isolated invented notes; desktop and 390/320-pixel layouts, preview/switch preservation and earlier packet/editor checks | Record any regression before a stable release |
| Windows browser automation | Fourteen scenarios passed in Windows Chromium and Edge: actual file inputs, saved downloads, extracted links, preserved notes and phone layouts; see [the browser guide](windows-browser-checks.md) | A person's Windows desktop session remains a separate follow-up |
| File input / native picker | Actual native Open selection/Cancel, Unicode paths, keep/replace/repeat and six rejection classes pass in both headed Windows channels; see [native results](native-windows-dialogs.md) | A person’s Windows 11 desktop/settings remain a separate follow-up |
| Completed browser downloads | Both headed channels used native Save As to save JSON/ZIP to chosen Unicode paths, verify exact bytes/manifests/extracted links and cancel without another completed file | Personal folder policies, printing and practical review remain separate |
| Practical packet review | Source definitions and audit rules are documented | Have a person review an invented packet for understandable facts, dates, comparisons, notes and limits |

Both the fourteen-scenario headless browser check and twelve-scenario headed native check now pass on Windows Server. Each native job records fifteen actual Open/Save actions with ownership proofs and screenshots. A person’s Windows 11 workflow and practical packet review remain pending; neither is inferred from these automated results.

## Windows acceptance procedure

Use a separate test copy or an invented report, keeping test observations separate from real evidence. Start with the [quickstart](quickstart.md). Record the code commit, Windows/browser versions, date and the result of each step.

1. Start the documented command on a fresh checkout. Confirm the app opens at the printed address and reports missing sources without a traceback. Stop it, start it again, and try a second server on the occupied port; the original server should stay available.
2. Load checked property and one explicitly selected annual sales source. Find an address and grouped ten-digit parcel ID. Review ambiguous results before selecting. Confirm its selected address, red outline/halo, nearby candidates and source dates. A geometry failure must leave recorded facts available.
3. Build a report, reopen it, preview/return from a nearby home and use Show selected in list after filtering. Prepare the notes editor, type a clearly invented purpose, then cancel a property switch. The report/editor and text should remain open.
4. Follow [the native import/download checklist](notes-transfer-checks.md#manual-repeat-checklist): actual saved JSON, keep/replace, repeated same-file import, malformed/wrong-context rejection and unchanged text after rejection. Record the native picker result itself.
5. Select or paste that explicit notes document for a packet. Download the ZIP, finish the browser save, extract it and open `packet.html`. Verify the original report link works from the extracted folder and the supplied notes remain marked unverified. Validate exact notes/manifest bytes using the existing packet checks if available.
6. Stop/restart the app and reopen the frozen report. Preserve the original report/source dates. Confirm saved notes and exported files still exist separately from the temporary browser form.

If a gate fails, record the concrete behavior and fix/retest it before treating that gate as complete. An unavailable verification environment remains pending rather than becoming a product failure or a passed check.

## Release record

Candidate `v0.1.0-beta.1` points to `bf898af`, tested on both platforms in [run 53200100307](https://github.com/henryrio08/the_red_line/actions/runs/53200100307). The real command check confirms occupied-port rejection and stop/restart on the same port. Personal-desktop and practical-review gates above remain pending; the separate native Windows Server result is now recorded.

Before tagging a candidate, run the full suite, check browser-script syntax, documentation links/inventory and existing evidence preservation. Push the source and wait for both CI platforms. Record the tested commit and run in release status, then tag that checkpoint with the known limits. Keep the source archive free of data, generated reports, notes, environments and credentials. A Git tag does not deploy a public service.
