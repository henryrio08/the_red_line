# The Red Line

A project exploring mortgage lending patterns in Milwaukee County and how they relate to historical redlining and neighborhood conditions.

## Starting question

How do mortgage application denial rates vary across Milwaukee County?

The first version will use 2024 Home Mortgage Disclosure Act (HMDA) data. Historical redlining maps and Census data will come later, followed by an interactive map and possible machine learning analysis.

## Plan and next session

Read the [file-by-file walkthrough](docs/file-guide.md) for explanations of the implemented code and why each file is needed. The [current checkpoint](docs/next-session.md) gives the next steps, the [project plan](PLAN.md) lays out the milestones, [the methods plan](docs/methods.md) defines the analysis, and [the data audit](docs/data-audit.md) records the initial checks and cohort counts.

## Completed data stage

The scripts now:

1. Inspect the original CSV and summarize recorded outcomes.
2. Select a defined 2024 Milwaukee County home-purchase cohort and audit every filter.
3. Aggregate decisions by tract while preserving county and unlocated totals.

Matching tract identifiers to boundary geometry is next. Any analysis should distinguish observed lending patterns from claims about their causes.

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
.\.venv\Scripts\python.exe src\explore.py
.\.venv\Scripts\python.exe src\prepare_hmda.py
.\.venv\Scripts\python.exe src\summarize_tracts.py
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

On macOS or Linux:

```sh
.venv/bin/python src/explore.py
.venv/bin/python src/prepare_hmda.py
.venv/bin/python src/summarize_tracts.py
.venv/bin/python -m unittest discover -s tests -v
```

Preparation must finish before summarization. Use `--csv PATH` on exploration or preparation to select a different local filename; use `--min-decisions 30` on summarization to change the display threshold.

Generated files stay in the ignored `data/processed` folder:

| Output | Contents |
| --- | --- |
| `hmda_2024_milwaukee_cohort.csv` | Selected records, preserving original columns. |
| `hmda_2024_milwaukee_audit.json` | Source/version details, exclusions, checksums, and counts. |
| `tract_summary_2024.csv` | Observed tract IDs, outcome counts, rates, and display eligibility. |
| `tract_summary_2024.json` | County/located/unlocated counts, thresholds, and coverage notes. |

The reference download produces 7,783 eligible decisions and 712 denials, with one record lacking a usable tract ID. There are 295 observed tract IDs; 174 meet the current 20-decision display threshold. A future map must use `display_denial_rate`, which is blank below that threshold. Actual boundary matching is still pending.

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

Project status: exploration, cohort preparation, and tract aggregation are implemented. The first geographic boundary join and map are next.
