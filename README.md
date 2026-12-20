# The Red Line

A project exploring mortgage lending patterns in Milwaukee County and how they relate to historical redlining and neighborhood conditions.

## Starting question

How do mortgage application denial rates vary across Milwaukee County?

The first version will use one year of Home Mortgage Disclosure Act (HMDA) data. Historical redlining maps and Census data will come later, followed by an interactive map and possible machine learning analysis.

## First milestone

Build a small Python script that:

1. Loads a sample of mortgage application data.
2. Filters it to Milwaukee County.
3. Prints the number of applications and the available columns.

After that, define which application outcomes belong in the denial-rate calculation, summarize applications by census tract, and map the results. Any analysis should distinguish observed lending patterns from claims about their causes.

## Local setup

Python 3.13 is the starting development version.

Run these commands from this folder, the one containing this README:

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

There are no third-party dependencies yet. Add them to `requirements.txt` as the project starts using them.

## Project layout

```text
the_red_line/
├── data/
│   ├── README.md       # data sources and download notes
│   ├── raw/            # original downloads, kept locally
│   └── processed/      # generated datasets, kept locally
├── notebooks/          # exploratory notebooks
├── src/                # Python scripts
├── .editorconfig       # basic formatting defaults
├── .gitignore
├── README.md
└── requirements.txt
```

## Data and configuration

Read [the data notes](data/README.md) before adding a dataset. Raw and processed datasets stay out of Git; their source and preparation notes belong in the repository.

The first milestone uses local data files and needs no API keys or `.env` file. Environment files are already ignored if credentials become necessary later.

## Working on the project

Keep changes small and commit completed steps with short, casual, lowercase messages. Push after every two or three commits, or when wrapping up a session.

Project status: initial setup. The data download and application code are the next steps.
