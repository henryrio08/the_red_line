# The Red Line

A project to help Milwaukee residents examine housing valuations, understand historical redlining, and gather evidence for informed review. The first implemented foundation is an audited map of mortgage lending patterns in Milwaukee County.

## Starting question

How do mortgage application denial rates vary across Milwaukee County?

The current map uses 2024 Home Mortgage Disclosure Act (HMDA) data. Next comes an address-report foundation: property facts, sourced area histories, transparent home comparisons, and an exportable evidence report. Sales updates and mortgage-rate context require separate verified sources; these features are not implemented yet. Read the [product vision](docs/product-vision.md) for the purpose, source findings, and implementation order.

## Plan and next session

Start with the [code-learning guide](docs/learning-guide.md) for architecture, every source function, Python concepts, and worked changes. Read the [file-by-file walkthrough](docs/file-guide.md) beside the code for detailed explanations. The [current checkpoint](docs/next-session.md) gives the next steps, the [project plan](PLAN.md) lays out the milestones, [the methods plan](docs/methods.md) defines the lending analysis, and [the data audit](docs/data-audit.md) records the initial checks and cohort counts.

## First map

The scripts now:

1. Inspect the original CSV and summarize recorded outcomes.
2. Select a defined 2024 Milwaukee County home-purchase cohort and audit every filter.
3. Aggregate decisions by tract while preserving county and unlocated totals.
4. Download and verify Census 2020 tract polygons, then join them to the summaries.
5. Generate an interactive HTML map with a legend, tract details, coverage counts, and a searchable table.

The first map is implemented. All 295 observed tract IDs match the 302 Census boundaries. Any analysis should distinguish observed lending patterns from claims about their causes; historical redlining and Census context are later layers.

## Local setup

Python 3.13 is the starting development version.

Run commands from this folder, the one containing this README. On Windows, create an environment with:

```powershell
py -m venv .venv
```

Use `.venv\Scripts\python.exe` as VS Code's interpreter. On macOS or Linux:

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

For later sessions, activate the existing environment with:

```sh
source .venv/bin/activate
```

Use `.venv/bin/python` as the interpreter in VS Code. Run `deactivate` to leave the environment.

CSV processing uses the standard library. Boundary downloads and the map stage add the tested versions in `requirements.txt`. On Windows, install them with `.\.venv\Scripts\python.exe -m pip install -r requirements.txt`; on macOS/Linux, use `.venv/bin/python -m pip install -r requirements.txt`.

## Run the pipeline

First download the raw CSV as described in [the data notes](data/README.md), and save it as `data/raw/hmda_2024_milwaukee.csv` on each computer. In Windows PowerShell:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe src\explore.py
.\.venv\Scripts\python.exe src\prepare_hmda.py
.\.venv\Scripts\python.exe src\summarize_tracts.py
.\.venv\Scripts\python.exe src\download_boundaries.py
.\.venv\Scripts\python.exe src\join_boundaries.py
.\.venv\Scripts\python.exe src\build_map.py
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
Start-Process .\reports\lending_map_2024.html
```

On macOS or Linux:

```sh
.venv/bin/python src/explore.py
.venv/bin/python src/prepare_hmda.py
.venv/bin/python src/summarize_tracts.py
.venv/bin/python src/download_boundaries.py
.venv/bin/python src/join_boundaries.py
.venv/bin/python src/build_map.py
.venv/bin/python -m unittest discover -s tests -v
```

Preparation must finish before summarization, and the join must finish before map generation. On macOS/Linux, open `reports/lending_map_2024.html` in a browser after building it. Internet access is needed for the first boundary download and for map libraries and street tiles. Cached boundaries are verified and reused; `--refresh` on the downloader obtains a new copy.

Use `--csv PATH` on exploration or preparation to select a different local filename. To change the display threshold, run summarization with `--min-decisions 30`, then rerun the join and map builder so their checksums and display fields remain consistent.

Generated files stay in the ignored `data/processed` folder:

| Output | Contents |
| --- | --- |
| `hmda_2024_milwaukee_cohort.csv` | Selected records, preserving original columns. |
| `hmda_2024_milwaukee_audit.json` | Source/version details, exclusions, checksums, and counts. |
| `tract_summary_2024.csv` | Observed tract IDs, outcome counts, rates, and display eligibility. |
| `tract_summary_2024.json` | County/located/unlocated counts, thresholds, and coverage notes. |
| `mapped_tracts_2024.geojson` | Every Census tract polygon joined to its outcome counts and display status. |
| `boundary_join_2024.json` | Matched/unmatched/unlocated accounting and geographic input provenance. |

The browser report and its metadata are saved in the ignored `reports` folder. The HTML contains aggregate tract data, not application-level records. It is generated locally and is not hosted automatically.

The reference download produces 7,783 eligible decisions and 712 denials, with one record lacking a usable tract ID. All 295 observed tract IDs match Census boundaries. The map shows rates for 174 tracts, labels 121 low-count tracts separately, and includes 7 polygons with no eligible decisions reported. It uses `display_denial_rate`, which is blank below the current 20-decision threshold.

## Project layout

```text
the_red_line/
├── data/
│   ├── README.md       # data sources and download notes
│   ├── raw/            # original downloads, kept locally
│   └── processed/      # generated datasets, kept locally
├── notebooks/          # exploratory notebooks
├── src/                # shared rules and executable Python scripts
├── tests/              # rules and pipeline checks using synthetic records
├── templates/          # map sidebar, styles, and tract-table search
├── docs/               # file walkthrough, methods, audit, and checkpoint
├── .editorconfig       # basic formatting defaults
├── .gitignore
├── README.md
├── PLAN.md
└── requirements.txt
```

## Data and configuration

Read [the data notes](data/README.md) before adding a dataset. Raw and processed datasets stay out of Git; their source and preparation notes belong in the repository.

The current pipeline uses local data files and needs no API keys or `.env` file. Environment files are already ignored if credentials become necessary later.

## Working on the project

Keep changes small and commit completed steps with short, casual, lowercase messages. Push after every two or three commits, or when wrapping up a session.

Project status: the first audited interactive lending map is complete. Next: verify the city property dictionary and sales records, then build the address-report foundation described in the product vision.
