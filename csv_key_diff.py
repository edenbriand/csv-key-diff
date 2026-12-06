#!/usr/bin/env python3
"""Compare UTF-8 CSV snapshots by stable keys."""
import argparse
import csv
import json
import sys


class InputError(ValueError):
    """Invalid input snapshot."""


def load(path, keys):
    with open(path, encoding="utf-8-sig", newline="") as stream:
        rows = csv.reader(stream, strict=True)
        try:
            header = next(rows, None)
            if not header or any(not name.strip() for name in header):
                raise InputError("missing or blank column name")
            if len(set(header)) != len(header):
                raise InputError("duplicate column names")
            missing = set(keys) - set(header)
            if missing:
                raise InputError(f"missing key columns: {', '.join(sorted(missing))}")
            records = {}
            for values in rows:
                if len(values) != len(header):
                    raise InputError("row has a different number of fields than the header")
                record = dict(zip(header, values))
                key = tuple(record[column] for column in keys)
                if any(not value.strip() for value in key):
                    raise InputError("blank key value")
                if key in records:
                    raise InputError("duplicate key")
                records[key] = record
            return set(header), records
        except (InputError, csv.Error, UnicodeError) as exc:
            raise InputError(f"{path}, near line {max(1, rows.line_num)}: {exc}") from exc


def compare(before_path, after_path, keys):
    old_columns, old = load(before_path, keys)
    new_columns, new = load(after_path, keys)
    if old_columns != new_columns:
        raise InputError("schema mismatch: "
                         f"removed={sorted(old_columns - new_columns)!r}, "
                         f"added={sorted(new_columns - old_columns)!r}")
    value_columns = sorted(old_columns - set(keys))
    added, removed, changed = [], [], []
    for key in sorted(old.keys() | new.keys()):
        label = dict(zip(keys, key))
        if key not in old:
            added.append(label)
        elif key not in new:
            removed.append(label)
        else:
            columns = [c for c in value_columns if old[key][c] != new[key][c]]
            if columns:
                changed.append({"key": label, "columns": columns})
    return {"added": added, "removed": removed, "changed": changed}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("before", help="earlier CSV snapshot")
    parser.add_argument("after", help="later CSV snapshot")
    parser.add_argument("--key", action="append", required=True, metavar="COLUMN",
                        help="key column, repeat for a composite key")
    parser.add_argument("--summary", action="store_true", help="omit row keys; print counts only")
    args = parser.parse_args()
    if any(not key.strip() for key in args.key) or len(set(args.key)) != len(args.key):
        parser.error("--key columns must be nonblank and unique")
    try:
        diff = compare(args.before, args.after, args.key)
    except (OSError, InputError) as exc:
        print(f"csv-key-diff: {exc}", file=sys.stderr)
        return 2
    counts = {kind: len(entries) for kind, entries in diff.items()}
    print(json.dumps({"counts": counts} if args.summary else {"counts": counts, **diff}, indent=2))
    return int(any(counts.values()))


if __name__ == "__main__":
    sys.exit(main())
