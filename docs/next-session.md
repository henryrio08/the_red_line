# Resume here

The exploration, cohort preparation, tract summaries, boundary join, and first map are implemented. Read the [file-by-file walkthrough](file-guide.md) for explanations before reviewing the code.

On Windows, run from the project folder containing `README.md`, `src`, and `data`:

```powershell
git pull --ff-only
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe src\prepare_hmda.py
.\.venv\Scripts\python.exe src\summarize_tracts.py
.\.venv\Scripts\python.exe src\download_boundaries.py
.\.venv\Scripts\python.exe src\join_boundaries.py
.\.venv\Scripts\python.exe src\build_map.py
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
Start-Process .\reports\lending_map_2024.html
```

Keep the local raw file named `data/raw/hmda_2024_milwaukee.csv`. The data, virtual environment, and generated reports are excluded from Git, so each computer needs its own copies. Requirements now include Folium for the map and certifi for verified HTTPS downloads. No API keys are needed for this stage. Internet access downloads the boundaries and loads map libraries and street tiles; the browser report is not fully offline.

Expected reference results:

- 31,163 raw records and 99 columns.
- 7,783 decisions in the full cohort, with 712 denials (9.15%).
- 7,782 decisions with usable tract identifiers and one unlocated decision.
- All 295 observed tract IDs match among 302 Census 2020 polygons; none are unmatched.
- The map displays 174 tract rates and separately labels 121 low-count tracts and 7 without eligible decisions reported.

The next milestone is a small Census context join, followed by historical redlining coverage. The current map describes 2024 lending outcomes only; it has no historical overlay or ML model yet. The generated HTML can be opened locally; a hosted website remains a later step.

## How we are working

- The assistant may write application code and continue across files as requested.
- Work file by file and save explanations of what each file does, how it works, and why it is needed in `docs/file-guide.md`.
- Keep setup instructions, the plan, and this checkpoint aligned with actual completed work.
- Commit completed steps with short, casual, lowercase messages. Push after every two or three commits.
