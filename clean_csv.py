from __future__ import annotations

import argparse
import csv
import io
import json
import re
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import TextIO


class CleanError(ValueError):
    pass


@dataclass(frozen=True)
class Report:
    rows_read: int
    rows_written: int
    empty_rows_removed: int
    duplicate_rows_removed: int
    cells_trimmed: int
    headers_renamed: int


def clean(source: TextIO) -> tuple[list[str], list[list[str]], Report]:
    reader = csv.reader(source, strict=True)

    try:
        original_headers = next(reader, None)

        if not original_headers:
            raise CleanError("CSV must contain a nonempty header row")

        headers = [
            re.sub(r"\s+", "_", value.strip().lower())
            for value in original_headers
        ]

        if any(not value for value in headers):
            raise CleanError("Column names must not be blank")

        if len(set(headers)) != len(headers):
            raise CleanError("Column names collide after normalization")

        rows = []
        seen: set[tuple[str, ...]] = set()

        read_count = 0
        empty_count = 0
        duplicate_count = 0
        trimmed_count = 0

        for row in reader:
            read_count += 1
            trimmed = [value.strip() for value in row]

            trimmed_count += sum(
                before != after
                for before, after in zip(row, trimmed)
            )

            if not trimmed or not any(trimmed):
                empty_count += 1
                continue

            if len(trimmed) != len(headers):
                raise CleanError(
                    f"CSV line {reader.line_num}: "
                    f"expected {len(headers)} fields; got {len(trimmed)}"
                )

            key = tuple(trimmed)

            if key in seen:
                duplicate_count += 1
                continue

            seen.add(key)
            rows.append(trimmed)

    except csv.Error as error:
        raise CleanError(
            f"Invalid CSV near line {reader.line_num}: {error}"
        ) from error

    report = Report(
        read_count,
        len(rows),
        empty_count,
        duplicate_count,
        trimmed_count,
        sum(
            before != after
            for before, after in zip(original_headers, headers)
        ),
    )

    return headers, rows, report


def render_csv(headers: list[str], rows: list[list[str]]) -> str:
    output = io.StringIO(newline="")
    writer = csv.writer(output, lineterminator="\n")
    writer.writerow(headers)
    writer.writerows(rows)

    return output.getvalue()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("input", type=Path)
    parser.add_argument("--output", type=Path, required=True)

    args = parser.parse_args(argv)

    try:
        with args.input.open(
            encoding="utf-8-sig",
            newline="",
        ) as source:
            headers, rows, report = clean(source)

        with args.output.open(
            "x",
            encoding="utf-8",
            newline="",
        ) as destination:
            destination.write(render_csv(headers, rows))

        print(json.dumps(asdict(report), indent=2))

    except (OSError, UnicodeError, CleanError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
