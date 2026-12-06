# CSV Key Diff

Compare two CSV exports by record ID instead of line number. Row reordering and column reordering don't create noise. The report lists records added or removed and which columns changed, without copying old or new cell values into the output.

```sh
python3 csv_key_diff.py before.csv after.csv --key customer_id
python3 csv_key_diff.py before.csv after.csv --key region --key customer_id --summary
```

Each key is a JSON object mapping column names to values. Added, removed, and changed entries are ordered by key. Changed entries include a sorted list of changed column names. Use `--summary` for counts only, for example when writing a report to CI logs. Diagnostics can include filenames and column names.

| Exit code | Meaning |
| --- | --- |
| 0 | Same records and values |
| 1 | At least one added, removed, or changed record |
| 2 | Invalid input or command-line usage |

Inputs are UTF-8 comma-separated CSV files with a header, optionally with a UTF-8 BOM. Column names and values are case-sensitive; values are compared as text, so `007` and `7` differ. Both snapshots must have the same columns, with unique names and nonblank, unique keys. Both snapshots are held in memory. Nothing is sent over the network.

Run tests with `python3 -B -m unittest -v`. No dependencies beyond Python 3.

MIT licensed.

The full report includes key values. Use `--summary` when keys themselves are sensitive.
