# Native Windows Open and Save As checks

This optional release check uses a visible browser and real Windows file dialogs on an isolated Windows runner. It complements the [headless browser checks](windows-browser-checks.md), which use browser chooser/download APIs. Both use invented parcels and temporary sources, never an existing homeowner's notes.

## What happens

The driver searches the map, selects a parcel, builds its report and opens the embedded editor. It then clicks the actual file controls and uses Windows controls to:

- Open and cancel the native Open dialog while keeping the form.
- Save notes JSON to a filename containing spaces, accented text and an emoji. Read the completed file and verify its Unicode purpose and observation.
- Choose a BOM/CRLF notes file, keep existing work, choose it again to replace the form, and repeat the same file once more.
- Reject malformed, oversize, wrong-subject, wrong-year, excluded-parcel and invalid-UTF-8 files without replacing current notes.
- Choose notes for the packet builder, save the resulting ZIP through native Save As, reconcile all manifest entries and exact supplied/original bytes, extract the packet and follow its relative report link.
- Reject a wrong-context packet file while preserving the previous packet and original reports.
- Cancel native Save As while keeping the edited form and its warning, and verify that no additional completed file appears.

Edge first offers **Save as** in its Downloads panel; the driver clicks that browser control before looking for the Windows dialog. Chromium may open Save As directly. Edge can retain an unfinished `.crdownload` after cancelling Save As. The result records such partial browser state separately: a temporary download is not a completed JSON copy. Cancellation runs last, and the owned browser is shut down afterward.

## Why ownership matters

Modern Edge can host its file dialog in a broker process with a different process ID from the browser. The driver enumerates visible native common dialogs through Win32, then proves that each candidate's owner-window chain or process ancestry leads back to the exact browser it launched. An unrelated Open dialog is never selected by title alone. The Windows runner itself can have unrelated system dialogs, which the driver leaves alone.

Before each action it records the native title, ownership proof and control metadata and captures a nonblank dialog screenshot. It addresses the filename Edit and Open/Save/Cancel buttons using their observed Windows control IDs. There is no `FileChooser.set_files`, `Download.save_as`, headless fallback or desktop-unlocking workaround. Ordinary page controls still use Playwright.

Filename entry selects the actual Edit control's text, replaces it with the full Unicode string through EM_REPLACESEL and reads it back using WM_GETTEXT before confirming. This avoids the [pinned tool's character-sized buffer](https://github.com/pywinauto/pywinauto/blob/0.6.9/pywinauto/controls/win32_controls.py#L799), which can be too short for an emoji's Windows UTF-16 representation. Setting only the displayed text with WM_SETTEXT left the dialog's saved filename at its original suggestion in a probe; selection/replacement sends the edit operation instead. The readback deliberately avoids [GetWindowText](https://learn.microsoft.com/en-us/windows/win32/api/winuser/nf-winuser-getwindowtextw), which Microsoft says cannot read another application's Edit text. The exact entered value is saved in the control record; a mismatch stops the action. A save must then produce that exact filesystem path, not merely close the dialog.

The browser runs in a new temporary profile with download prompting enabled. It is launched externally and attached with Playwright's documented `no_defaults=True` CDP option so the browser retains its normal download behavior. Destination filenames must be inside the fresh invented artifact folder and must not exist already; the check does not approve overwriting a file.

## Files to learn

| File | Purpose |
| --- | --- |
| [Native driver](../tests/native_windows_dialogs.py) | Own the headed browser, verify native window ownership, perform file actions, check completed files and write the result. |
| [Invented fixture](../tests/browser_fixture.py) | Run the actual local server and builders using three invented checked parcels. |
| [Optional requirements](../requirements-native-windows.txt) | Add Windows control automation and screenshots to the existing optional Playwright requirements. Normal app installation is unchanged. |
| [Native workflow](../.github/workflows/windows-native-dialogs.yml) | Run separate headed Chromium and Edge jobs, record desktop capability and keep invented diagnostics for seven days. |

`ownership` establishes the browser relationship. `native_action` starts a Windows worker before clicking the page control, because a modal dialog can block the page click from finishing. The worker captures the dialog and clicks its real button. `exercise` runs the app workflow and uses small `choose`/`save` helpers; saving waits for stable nonempty filesystem bytes. The shared `check_packet` function only verifies/extracts the completed archive; it does not save it. `run` owns the temporary profile, fixture, browser process and result file. `main` rejects a non-Windows host and validates the chosen channel/output folder.

## Repeat on an isolated Windows desktop

Use an interactive, unlocked test desktop and a separate checkout. Do not run it while doing other work on that desktop: actual mouse clicks need focus. The driver will not unlock a session or change system policies.

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-native-windows.txt
.\.venv\Scripts\python.exe -m playwright install chromium
.\.venv\Scripts\python.exe tests\native_windows_dialogs.py --browser chromium --output-dir reports\native-dialog-checks\chromium-repeat
.\.venv\Scripts\python.exe tests\native_windows_dialogs.py --browser msedge --output-dir reports\native-dialog-checks\edge-repeat
```

Edge must already be installed. Choose a new output folder for each command. Results and invented files are ignored by Git. The workflow artifact includes result.json, per-dialog screenshots/control records and saved files. A failure can also capture the entire dedicated GitHub runner desktop; that broader capture is disabled on a local developer desktop.

## Scope of the result

A pass establishes the recorded native actions on the recorded Windows Server/browser versions. It does not establish a person's Windows 11 settings, extensions, download restrictions, printing experience or understanding of the evidence. Practical packet review and the [desktop acceptance procedure](beta-checklist.md#windows-acceptance-procedure) remain separate. No publisher acquisition or DOR agreement is involved in this invented-data test.

## January 1, 2027 completed native run

Both jobs passed at commit `630cfb1` in [run 53207045376](https://github.com/henryrio08/the_red_line/actions/runs/53207045376). These were headed browsers on Windows Server 2025 build 26100 with Python 3.13.17. Each result explicitly records that browser chooser and download-save APIs were not used.

| Recorded result | Chromium | Microsoft Edge |
| --- | --- | --- |
| Browser version | 161.0.8219.4 | 159.0.4402.55 |
| Passed named scenarios | 12 | 12 |
| Actual owned native dialog actions | 15 | 15 |
| Completed notes JSON | 421 bytes | 421 bytes |
| Completed packet ZIP | 24,916 bytes | 24,915 bytes |
| Reconciled manifest files | 5 | 5 |
| Additional completed file after Save As cancellation | None | None |
| Unfinished browser download at cancellation checkpoint | None | One 457-byte `.crdownload` |

Both notes files have SHA-256 `fe12808f468d63cab8f49d1c72ca387bdba048c115da85b8fc83183e933f9d29`. Chromium's packet has SHA-256 `a10a69fbf4035ad2a3df535f269d2ad2032eb38fbd18c1b01312010ecc173e73`; Edge's has `d0b680c04bed1cd1568b325ec3ded547a37aa7a3492ba8c1435b0915e58d259d`. Independently generated report timestamps can change ZIP bytes; each packet reconciled against its own exact originals and supplied notes.

Both saved `évidence notes 😀.json` and `évidence packet 😀.zip` at the entered paths. The imported file was `import évidence 😀.json`, including its BOM/CRLF bytes. Open cancellation, keep/replace/same-file repeat, all six rejection classes, packet-file rejection/preservation, native Save As cancellation and the extracted report link completed. Every native action recorded an owner-window relationship back to its launched browser; Edge's three download actions also recorded its intermediate Save as panel click.

The same source checkpoint passed all fourteen headless scenarios per channel in [run 53207045266](https://github.com/henryrio08/the_red_line/actions/runs/53207045266), and all 273 ordinary tests on Windows/Linux in [run 53207045417](https://github.com/henryrio08/the_red_line/actions/runs/53207045417). Artifacts named `windows-native-dialogs-chromium` and `windows-native-dialogs-msedge` retain the invented files, per-dialog control records/screenshots and complete result.json until January 8. This document preserves the observed counts, versions and file identities after those artifacts expire.

No production application code changed during this native-dialog task. The fixes were in the optional test tool's window ownership, Unicode entry, event synchronization and result accounting. Existing saved reports, packets and source history were not test inputs.
