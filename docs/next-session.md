# Resume here

The lending-map pipeline and local property snapshots, address lookup, and facts reports are implemented. Read the [learning guide](learning-guide.md) for architecture and practice changes, then the [file-by-file walkthrough](file-guide.md) beside the code. The [product vision](product-vision.md) records the anti-redlining purpose.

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

## Run the new property workflow

After pulling and installing requirements on Windows:

```powershell
.\.venv\Scripts\python.exe src\download_properties.py mprop
.\.venv\Scripts\python.exe src\download_properties.py sales_2024
.\.venv\Scripts\python.exe src\property_lookup.py --address "W VILLA AV"
.\.venv\Scripts\python.exe src\property_lookup.py --taxkey "0730430000"
Start-Process .\reports\property_0730430000.html
```

The taxkey is a checked example; choose another from your address results when reviewing another property. Search lists candidates in the terminal. A report includes recorded property facts, assessment year, all matching 2024 source sales, and source dates, plus an accompanying JSON audit. It does not estimate value. The full suite now has 44 tests.

Expected property reference: 159,950 MPROP records, 5,690 sales rows, and five sales rows without a current parcel match. Snapshots are local and ignored, so download them separately on Windows. Downloads reuse a checked cache unless `--refresh` is supplied; refreshing retains earlier snapshots. Read the [source audit](property-data.md) for incomplete fields and coverage.

Next: verify city parcel geometry and archival map coverage before assigning sourced history cards to a property. Do not directly reuse the dictionary's older tract codes for the 2020 map. Then add transparent comparisons and richer evidence exports. Automatic sales refresh, current neighborhood mortgage quotes, valuation modeling, and hosting remain later work.

## How we are working

- The assistant may write application code and continue across files as requested.
- Work file by file and save explanations of what each file does, how it works, and why it is needed in `docs/file-guide.md`.
- Keep `docs/learning-guide.md` current and review it against all finished code when the expanded baseline is complete, so the user can study and make changes independently.
- Keep setup instructions, the plan, and this checkpoint aligned with actual completed work.
- Commit completed steps with short, casual, lowercase messages. Push after every two or three commits.
