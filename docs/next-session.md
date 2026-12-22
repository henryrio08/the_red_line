# Resume here

The next coding exercise is unchanged. Create `src/explore.py` and write a script that:

1. Opens `data/raw/hmda_2024_milwaukee.csv`.
2. Prints the column names.
3. Counts the data rows, excluding the header.

Use Python's built-in `csv.DictReader`. It reads each row as a dictionary, and its `.fieldnames` attribute gives the column names. There are no additional packages to install for this step.

Run it from the folder containing this project's `README.md` and `src/`. In the current workspace, that is the inner `red_line/the_red_line` checkout:

```sh
.venv/bin/python src/explore.py
```

The expected result is **99 columns and 31,163 records**. Work on this reader before adding cohort filters or denial-rate calculations. Once the file is saved, review its output together and work through any errors.

## How we are working

- The user writes the application code. The assistant helps with explanations, hints, debugging, and review; source-code edits require an explicit request.
- The assistant can maintain the setup and planning documents as requested.
- Work through one small coding checkpoint at a time. The full plan is a reference, not an assignment to implement everything at once.
- Commit completed steps with short, casual, lowercase messages. Push after every two or three commits.

The first exploration script has not been written as part of planning. See [the project plan](../PLAN.md) when ready for the later milestones.
