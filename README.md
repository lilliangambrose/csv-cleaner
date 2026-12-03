# CSV Cleaner

A Python tool for cleaning up CSV exports. It trims extra spaces, removes empty and duplicate rows, and prints a report showing what changed.

## Run it

You need Python 3.10 or newer. There are no extra packages to install.

From the project folder, run:

```bash
python3 clean_csv.py examples/messy_entries.csv --output cleaned.csv
```

Use a new output filename each time. The program protects existing files from being overwritten.

## What it does

- Changes headers such as ` Entry ID ` to `entry_id`.
- Trims spaces from the beginning and end of each value.
- Removes completely empty rows.
- Removes duplicate rows after trimming, keeping the first occurrence.
- Checks for blank or conflicting column names and incorrect row lengths.

Duplicate checks compare every column. Records with the same ID but different data are kept.

Values stay as text, so an ID such as `001` keeps its leading zeros.

## Sample output

The included sample produces:

```csv
entry_id,title,category
E101,Morning Light,Landscape
E102,City Rain,Street
E103,"Light, Shadow",Portrait
```

The comma in “Light, Shadow” stays inside the title field.

## Cleanup report

The sample also prints:

```json
{
  "rows_read": 7,
  "rows_written": 3,
  "empty_rows_removed": 2,
  "duplicate_rows_removed": 2,
  "cells_trimmed": 8,
  "headers_renamed": 3
}
```

Row counts refer to CSV records. A quoted value can contain a line break without becoming a separate record.

## Tests

Run:

```bash
python3 -m unittest discover -s tests -v
```

The 10 tests check the sample output, duplicate handling, quoted fields, Unicode, repeated cleaning, invalid input, and protection of existing files.
