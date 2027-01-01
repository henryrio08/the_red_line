# Start using the local beta on Windows

Use this guide to run the app. Use [the whole-project explanation](project-breakdown.md) when you want to understand or change its code. [The beta checklist](beta-checklist.md) records what has been checked and the remaining personal-desktop/practical review, separately from completed headless browser and native Windows dialog automation.

## Open the right folder

Open the repository folder in VS Code: it contains `README.md`, `requirements.txt`, `src` and `templates`. Open a PowerShell terminal there. The project is tested with Python 3.13. Check that its launcher works:

```powershell
py -3.13 --version
```

If that command cannot find Python, install/repair the Python interpreter or select an already installed supported interpreter. The VS Code Python extension does not itself install the interpreter. [The full setup guide](local-app.md) explains the project environment.

## Install once, then start

Create the environment only if `.venv` does not already exist:

```powershell
py -3.13 -m venv .venv
```

Install the pinned packages and start the app:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe src\serve.py
```

Open [http://127.0.0.1:8767/](http://127.0.0.1:8767/) in your browser. Keep the terminal open. Press Ctrl+C there to stop the app. On later days, run just the last start command. No `.env`, API key, account or Node installation is needed for normal use.

If port 8767 is already being used, either use that running app or start a separate instance with `--port 8768` and open the address it prints. Each computer needs its own server; a localhost link points to the computer where you open it.

## Make your first evidence report

1. Open **Sources & data**. Download missing **City property records** and the annual sales source you want. Source downloads need internet access. The currently supported annual resources are 2024, 2025 and 2026; a new calendar year does not silently change those sources.
2. Use **Find a home** with an address or full parcel ID, such as `10376 West Villa Avenue` or `073-0430-000`, then choose the exact parcel. Nearby list rows can locate a loaded outline before you select it. [The finder guide](property-finder.md) explains those controls.
3. Choose the intended sales year and build the evidence report. Read the physical differences, coverage and source dates. The report is a saved version; a later data refresh will not rewrite it.
4. If you want observations, prepare its notes editor. Keep a downloaded notes JSON copy. To include it in a packet, explicitly select that file or paste its complete JSON in the workspace. An open editor does not attach its notes automatically. Pasted import is available separately from the native file picker.
5. Build and download the evidence ZIP. Finish the browser's save step, extract the whole ZIP, and open `packet.html` from the extracted folder. Keep the companion files together so links work. Notes remain supplied observations, separate from the city records.

You can export a packet without notes. Geometry or optional historical/lending layers can be unavailable while checked property facts and saved reports remain usable. No street basemap is configured.

## Keep your work

Browser form text is temporary. Save notes JSON or a browser draft before leaving; a downloaded JSON copy is the portable file. Reports and exported packets live under the local `reports` folder. Downloaded checked sources live under `data`. Git does not back up either folder or your private notes.

With the server stopped, copy `data`, `reports`, and notes saved elsewhere to a separate backup location. Keep their folder structure and original files. To move computers, install the project/packages there and copy the local data/report folders separately. Keep the original copy until you can reopen its reports on the other machine. An old saved report keeps its original bytes and appearance after a code update.

## Common startup problems

| What you see | What to check |
| --- | --- |
| `.venv` Python is not recognized | Confirm the terminal is in the repository, create the environment there and use the Windows `Scripts` path above. The Mac `.venv/bin/python` path does not apply on Windows. |
| `py -3.13` cannot find Python | Check the installed interpreter separately from the VS Code extension. Use its actual interpreter command to create `.venv`. |
| `ModuleNotFoundError` | Install requirements with this project's explicit `.venv\Scripts\python.exe`; installing into another interpreter will not update this environment. |
| Could not start the local app | Read the error. For an occupied port, use the already running instance or a different `--port`. |
| Local data is missing | Use Sources & data to obtain the property snapshot and the chosen year's sales; another computer's downloads do not automatically appear here. |
| Outlines or address labels cannot update | Keep the report open and use the relevant retry control or address search. Check the displayed source dates; a service outage is not evidence that no properties exist. |

For source imports, automatic checks, historical context and all file locations, continue with [the complete app guide](local-app.md). Read [release status](release-status.md) for verified results and known limits.
