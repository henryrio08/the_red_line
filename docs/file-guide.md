# File-by-file walkthrough

This is the reading guide for the code completed so far. It explains the purpose, main steps, and reason for each file. The assistant now implements files and saves explanations here; the user can review the changes at their own pace.

## 1. `src/hmda.py`: shared lending rules

This file holds definitions that several scripts need. It does not read the dataset merely because another file imports it.

- Paths locate `data/raw` and `data/processed` from the repository, independently of the terminal's working folder. `Path` builds paths correctly on Windows and macOS.
- `ACTION_LABELS` translates numeric strings into outcome descriptions. `DECISION_ACTIONS` selects codes 1, 2, and 3 for our denominator.
- `COHORT_FILTERS` describes the full analysis cohort as ordered triples: a name, a CSV field, and allowed values. `is_cohort_member` requires all of them. Exempt flags such as `1111` remain excluded, with no assumption that they mean no.
- `check_columns` rejects missing or duplicate headers. `check_row` rejects uneven rows and unknown outcome codes. These checks catch input problems before calculations look plausible.
- `decision_summary` calculates outcome counts and the denial rate in one place. A rate is a number from 0 to 1; no decisions produces `None`, which JSON represents as `null`.
- `has_usable_tract` checks an identifier's length, ASCII digits, and county prefix. Passing this check does not prove that a matching boundary exists.
- `file_sha256` identifies an exact file for reproducibility. `write_json` saves readable metadata. `check_output_paths` prevents exports from overwriting source files.

Keeping these rules together prevents the exploration, preparation, and aggregation scripts from quietly using different definitions. A `frozenset` is an unchangeable collection used for membership checks such as `action in DECISION_ACTIONS`.

## 2. `src/explore.py`: inspect the original download

This is the first program we worked through together. It reads the CSV and prints its columns, total records, outcome counts, and two decision summaries. It leaves the source file unchanged.

`argparse` supports an optional `--csv` argument. Without it, the script uses the standard `hmda_2024_milwaukee.csv` filename. `csv.DictReader` produces a dictionary for each row; `Counter` accumulates totals without loading the entire CSV into memory. The counters for all outcomes and principal-residence home purchases remain separate.

The purchase counter requires action 1, 2, or 3; home-purchase purpose 1; and principal-residence occupancy 1. This is an intermediate group, before the full property and product filters. The shared `decision_summary` function supplies the calculation, while `print_decision_summary` handles the terminal formatting. `:.2%` prints a ratio as a percentage with two decimal places; `:,` adds thousands separators.

The `with` block closes the file automatically. `utf-8-sig` handles UTF-8 files with or without a byte-order marker. A `try`/`except` block turns file and validation failures into readable errors and a failing exit status. `main()` organizes the work, and the `if __name__ == "__main__"` guard runs it only when the file is executed directly.

For our reference download, the program finds 31,163 records and 99 columns. All-purpose decisions total 24,514, including 5,943 denials (24.24%). The intermediate purchase group has 8,428 decisions and 872 denials (10.35%). Those summaries describe different application groups; they are not historical-redlining findings.

## 3. `tests/test_hmda.py`: check the rules with small examples

These tests use Python's built-in `unittest` module. Each test checks a meaningful analysis rule: all loan types are allowed, each cohort condition can exclude a record, exempt flags stay excluded, purchased and withdrawn records do not enter the denominator, empty groups have no rate, and malformed identifiers or CSV records are rejected.

The examples are invented and small enough to calculate by hand. This gives us a check independent of the real dataset's totals. `eligible_row()` supplies a valid starting record; tests change one field at a time. The path setup lets the test runner import our scripts from the repository's `src` folder.

Run the checks from the project folder with `python -m unittest discover -s tests -v`, using the project's Python executable.

## 4. `src/prepare_hmda.py`: build the analysis cohort

Exploration helped us understand the download. Preparation produces the consistent set of records that later analysis will use. `prepare(source, output_dir)` reads the original CSV, applies the full shared cohort definition, and writes two files in the ignored `data/processed` folder:

- `hmda_2024_milwaukee_cohort.csv` preserves every original column for selected records, including records whose tract identifier is missing.
- `hmda_2024_milwaukee_audit.json` records source and output checksums, the cohort version, row counts, every filter's input and output counts, excluded values, and county/unlocated summaries.

The inner loop checks filters in order. `break` stops at the first failed condition, attributing an exclusion once. Python's `for/else` runs its `else` block only when the loop finishes without `break`; that is where accepted records are written. This makes each step's removals reconcile with the preceding step. Exempt values appear explicitly in the audit rather than becoming silent missing data.

`tempfile.TemporaryDirectory` holds incomplete outputs while the program validates the entire source. The script checks that the source did not change during reading, then replaces the final files only after processing succeeds. This preserves prior exports when a bad source fails partway through. The two final replacements are separate filesystem operations; downstream checksum checks will detect an interrupted or mismatched CSV/audit pair.

The command accepts `--csv` and `--output-dir`; neither option is needed for our usual folder layout. Errors return a nonzero exit status with a readable message. The CLI prints filter counts so a person can follow the narrowing process before trusting the output.

The reference cohort has 7,783 decisions and 712 denials (9.15%). One denied record lacks a usable tract identifier. Keeping it in the county total prevents the later map from silently changing the county's denominator.

## 5. `tests/test_pipeline.py`: check exports and file handling

This test file builds small CSVs in temporary folders, runs preparation, and reads back its files. Its independent sample includes eligible records, nondecision outcomes, a different county, an investment property, an exempt product flag, and a missing tract.

The checks verify exact totals and exclusion counts, unchanged source bytes, matching checksums, readable JSON, empty datasets, preservation of repeated-looking records, and preservation of previous outputs when a later source is invalid. Generated test files are removed automatically when each test finishes. No real mortgage records are committed as test fixtures.
