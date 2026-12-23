# Resume here

The exploration, cohort preparation, tract summaries, boundary join, and first map are implemented. Read the [learning guide](learning-guide.md) for the architecture and practice changes, then the [file-by-file walkthrough](file-guide.md) beside the code. The [product vision](product-vision.md) records the expanded anti-redlining purpose and source research.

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

The next milestone is to inspect the official city property dictionary and a sales sample: parcel identifiers, physical fields and units, dates, transaction types, coverage, and permitted refresh route. Then build an address/parcel facts view, followed by sourced historical cards and transparent comparisons with an evidence export. City records need explicit city-only coverage within the county-wide project. The research so far verified catalog descriptions, not the property-record schema or a working sale feed.

The current map describes 2024 lending outcomes only. It has no address search, sales watch, historical overlay, current local rate feed, or valuation model yet. The generated HTML opens locally; hosting remains a later step. The broader plan distinguishes daily property-file updates, recorded-sale publication timing, weekly national mortgage benchmarks, and historical HMDA rates.

## How we are working

- The assistant may write application code and continue across files as requested.
- Work file by file and save explanations of what each file does, how it works, and why it is needed in `docs/file-guide.md`.
- Keep `docs/learning-guide.md` current and review it against all finished code when the expanded baseline is complete, so the user can study and make changes independently.
- Keep setup instructions, the plan, and this checkpoint aligned with actual completed work.
- Commit completed steps with short, casual, lowercase messages. Push after every two or three commits.
