# Windows browser file-transfer checks

These optional checks run the real local app and notes editor in Windows Chromium and Microsoft Edge on GitHub's Windows runner. They use three invented parcels and temporary checked sources. They do not read a real homeowner's notes or contact the city/DOR publishers.

For the later passed headed run using actual Windows Open/Save controls, see [native Windows checks](native-windows-dialogs.md). The historical results below describe this headless driver only.

The separate [windows browser workflow](../.github/workflows/windows-browser.yml) runs alongside the ordinary Python/Node regression suite. Normal app installation still uses only requirements.txt. Browser automation is an optional development/release tool, reusing the pinned Playwright version already used by the monthly-download helper.

## What the driver checks

| Area | Observed action and required outcome |
| --- | --- |
| App workflow | Search a grouped parcel ID, choose the exact record and build a real frozen report. |
| Notes download | Fill a purpose and dated observation with emoji/literal markup, download JSON and save a nonempty file with the expected name and contents. Edited work's leave-page warning remains active. |
| File input | Click the actual file control, handle its FileChooser event and supply a real JSON path. UTF-8 BOM and CRLF survive import; keep/replace protects current work; selecting the same file again triggers another import. |
| Empty selection | Supply an empty file selection and retain current notes. This does not click the native dialog's Cancel button. |
| Invalid imports | Reject malformed JSON, oversize files, wrong subject/year, excluded parcels and invalid UTF-8 without changing accepted notes. |
| Packet download | Select a real notes file in the workspace, build the packet, save its ZIP and verify every manifest size/hash plus exact original-report and notes bytes. |
| Extracted reading | Extract into a folder with a Unicode name, open packet.html from disk, verify cover/observation text and follow its relative original-report link. |
| Failure preservation | Reject a wrong-context packet file while keeping the existing packet link/files. Cancel a property switch and retain the report, editor text and selected file. |
| Layout | Check 390/320-pixel page containment without changing the notes; capture invented-data screenshots. |

The optional driver fails on the first unmet assertion and records only scenarios actually completed. Browser versions, OS, source commit, headless mode, completed file identities and page errors are saved in result.json. A trace and screenshots support diagnosis. Results use ignored reports/browser-checks folders, and the workflow retains only the invented artifacts for seven days. All external page requests are blocked; the actual publishers are outside this fixture.

## Read the result correctly

A passed browser run establishes execution in a real browser on the recorded Windows runner, actual HTML file-control integration and completed files saved through the browser download API. The file chooser is handled programmatically and the downloads use Playwright's save_as operation. Neither operation proves a person's click in Windows Explorer's native Open dialog or the native Save As dialog. The runner is Windows Server, not an observed Windows 11 desktop session.

Native dialog selection/cancellation now pass in the separate [headed Windows Server run](native-windows-dialogs.md). A person’s local folder settings, printing, Windows desktop-specific policies/extensions and practical packet review remain separate observations. The broader local-beta gates are in [the checklist](beta-checklist.md). Do not infer those observations from the headless run.

For the precise API meanings, see [Playwright file choosers](https://playwright.dev/python/docs/api/class-filechooser), [completed downloads](https://playwright.dev/python/docs/downloads) and [browser channels](https://playwright.dev/python/docs/browsers). The workflow uses the runner's installed Edge rather than running a second Edge installer; Chromium uses Playwright's matching browser build.

## Repeat on a Windows development or CI machine

Use an isolated test checkout, not a folder containing work you intend to edit during the run. Install the existing optional requirements and matching Chromium build:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-retr-browser.txt
.\.venv\Scripts\python.exe -m playwright install chromium
.\.venv\Scripts\python.exe tests\browser_windows.py --browser chromium --output-dir reports\browser-checks\chromium-manual
```

Microsoft Edge must already be installed for its channel:

```powershell
.\.venv\Scripts\python.exe tests\browser_windows.py --browser msedge --output-dir reports\browser-checks\edge-manual
```

Choose a new output folder for each run; the driver refuses to overwrite an existing one. It deliberately refuses a non-Windows host so a Mac result cannot accidentally be described as a Windows check. See the workflow run's browser artifact for result.json, saved invented files and diagnostics. The ordinary suite can run without Playwright or installed browsers.

## Encoding preservation

Newly generated editors decode a file's ArrayBuffer as strict UTF-8 before JSON validation. A UTF-8 encoding mark is accepted; invalid bytes are rejected instead of being silently replaced with a different character. Legitimately encoded Unicode replacement characters and emoji remain valid text. Pasted JSON is explicitly encoded through a UTF-8 Blob and uses the same decoder. Prepare a new editor after updating code; previously frozen editor HTML contains its original script.

## Verification record

The first browser run exposed the invalid-UTF-8 acceptance issue after completing chooser keep/replace/repeat and earlier rejection checks. The focused decoder regression reproduced it with a real Blob. After the fix, Chromium reached completed packet saving and exact-byte manifest checks. A later harness correction locates the purpose on the cover and the dated statement in the observations section. Complete final-run results are recorded in [release status](release-status.md) and [the transfer log](notes-transfer-checks.md); partial/failed runs are not counted as a completed browser pass.


## January 1, 2027 completed Windows runs

Commit `e9c12ef` passed all fourteen named browser scenarios in both channels in [run 53201751400](https://github.com/henryrio08/the_red_line/actions/runs/53201751400). The ordinary 273-test suite also passed Windows/Linux in [run 53201751295](https://github.com/henryrio08/the_red_line/actions/runs/53201751295).

| Recorded environment | Chromium | Microsoft Edge |
| --- | --- | --- |
| OS | Windows Server 2025, build 26100 | Windows Server 2025, build 26100 |
| Python | 3.13.17 | 3.13.17 |
| Browser version | 161.0.8219.4 | 159.0.4402.55 |
| Mode | Headless Chromium channel | Headless msedge channel |
| Completed named scenarios | 14 | 14 |
| Actual saved notes JSON | 438 bytes | 438 bytes |
| Actual saved packet ZIP | 24,935 bytes | 24,934 bytes |
| Reconciled manifest files | 5 | 5 |
| Page errors / attempted external page requests | 0 / 0 | 0 / 0 |

Both notes downloads have SHA-256 `41de8de59fe67aca3f2b1ed1ed3f8c6ccfa913cf37bf5eb219c0210df860ed2e`. Each packet retains the selected BOM/CRLF input exactly and every original file/hash reconciles within its own manifest. Packet sizes/hashes differ because independently generated reports have different timestamps; they are not supposed to be byte-identical across runs.

The run artifacts contain result.json, the completed invented downloads, extracted files, screenshots and trace. They expire after seven days; this record saves the observed environment and outcomes. These results complete the automated Windows browser/file-transfer check, while native OS dialog clicks and practical desktop review remain explicitly unverified.

To obtain the new embedded decoder safely, save/copy existing notes first, reload the workspace, reopen the same frozen report and prepare a new editor. Reimport the kept notes there. Opening an older generated editor HTML file retains its original script.


## Final Windows browser verification record

The final code/workflow checkpoint `dec758e` again passed all fourteen scenarios in both Windows browser channels in [run 53202432107](https://github.com/henryrio08/the_red_line/actions/runs/53202432107). Chromium 161.0.8219.4 and Edge 159.0.4402.55 each saved the same 438-byte notes JSON, completed their own ZIP download and reconciled all five manifest files and exact supplied/original bytes. Neither reported page errors or attempted external page requests. Native OS dialog clicks remain unverified, as explicitly recorded by the driver.

All 273 ordinary tests passed Windows/Linux in [run 53202432109](https://github.com/henryrio08/the_red_line/actions/runs/53202432109). A clean source archive at that checkpoint also passed all 273 locally without ignored data/reports or an environment, using the installed dependencies. Script syntax and dependency consistency passed. The source inventory remains 157 Python functions/55 methods; 361 local links across 33 Markdown files and code fences were checked.

All six original app report pairs, three recorded original hashes and six existing packet manifests verify. Real state-price history remains three sources/900 groups/900 observations/zero unresolved. Browser files/artifacts contain invented evidence only. The real preview remains running and temporary test processes have stopped. This documentation-only follow-up records those results and clarifies the current editor/remaining native-dialog gates.
