# Resume here

The exploration, cohort preparation, and tract-summary scripts are implemented. Read the [file-by-file walkthrough](file-guide.md) for explanations before reviewing the code.

On Windows, run from the project folder containing `README.md`, `src`, and `data`:

```powershell
git pull --ff-only
.\.venv\Scripts\python.exe src\prepare_hmda.py
.\.venv\Scripts\python.exe src\summarize_tracts.py
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

Keep the local raw file named `data/raw/hmda_2024_milwaukee.csv`. The data and virtual environment are excluded from Git, so each computer needs its own copies. The pipeline regenerates processed files locally; it needs no third-party packages or API keys.

Expected reference results:

- 31,163 raw records and 99 columns.
- 7,783 decisions in the full cohort, with 712 denials (9.15%).
- 7,782 decisions with usable tract identifiers and one unlocated decision.
- 295 observed tract IDs, with 174 meeting the current 20-decision display threshold.

The next milestone is downloading the 2020 tract boundaries, matching identifiers, and auditing unmatched records before building the first map. No boundary join, historical overlay, Census context join, or model has been implemented yet.

## How we are working

- The assistant may write application code and continue across files as requested.
- Work file by file and save explanations of what each file does, how it works, and why it is needed in `docs/file-guide.md`.
- Keep setup instructions, the plan, and this checkpoint aligned with actual completed work.
- Commit completed steps with short, casual, lowercase messages. Push after every two or three commits.
