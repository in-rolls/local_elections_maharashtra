"""Inventory a private RTI folder and isolate unreviewed sarpanch workbook rows."""

import argparse
import csv
import hashlib
import re
import subprocess
from collections import defaultdict
from pathlib import Path

import openpyxl
import pyarrow.parquet as pq

from local_elections_maharashtra.paths import MANUAL, RELEASE, ROOT

ROSTERS = MANUAL / "rti_rosters"
LOCATION = ("Districtname", "SubDistrictname", "LBName_LL", "LBName")
PERIODS = ("2005-10", "2010-15", "2015-20", "2021-25")
FIELDS = LOCATION + PERIODS


def read(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def write(path, rows):
    with path.open("x", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def inventory(root):
    known = {r["sha256"] for r in read(ROSTERS / "documents.csv")}
    groups = defaultdict(list)
    for path in sorted(root.rglob("*")):
        if path.is_file() and not path.name.startswith("."):
            with path.open("rb") as stream:
                groups[hashlib.file_digest(stream, "sha256").hexdigest()].append(path)
    for digest, paths in groups.items():
        pages = ""
        if paths[0].suffix.lower() == ".pdf":
            info = subprocess.check_output(["pdfinfo", paths[0]], text=True)
            pages = int(re.search(r"(?m)^Pages:\s+(\d+)", info)[1])
        for path in paths:
            yield dict(
                path=str(path.relative_to(root)),
                sha256=digest,
                copies=len(paths),
                in_document_manifest=digest in known,
                pages=pages,
            )


def cells(row):
    return tuple(str(row[field] or "").strip() for field in FIELDS)


def compare_sheet(path, rows):
    book = openpyxl.load_workbook(path, read_only=True, data_only=True)
    try:
        values = iter(book["Reservation Data"].values)
        header = next(values)
        if not set(FIELDS).issubset(header):
            raise ValueError("Missing workbook fields")
        count = 0
        for count, values_row in enumerate(values, 1):
            actual = cells(
                dict.fromkeys(FIELDS) | dict(zip(header, values_row, strict=False))
            )
            if count > len(rows):
                if any(actual):
                    raise ValueError(f"Extra Excel data at line {count + 1}")
            elif actual != cells(rows[count - 1]):
                raise ValueError(f"Excel differs from CSV at line {count + 1}")
        if count < len(rows):
            raise ValueError("Short Excel sheet")
    finally:
        book.close()


def remaining(rows, used):
    included = set()
    for row in used:
        number = int(row["original_row_number"])
        if (
            number in included
            or not 1 <= number <= len(rows)
            or cells(rows[number - 1]) != cells(row)
        ):
            raise ValueError(f"Check original workbook row {number}")
        included.add(number)
    for number, row in enumerate(rows, 1):
        if number not in included and any(row[k].strip() for k in PERIODS):
            yield {"original_row_number": number, **{k: row[k] for k in FIELDS}}


def key(*names):
    return tuple(" ".join((v or "").casefold().split()) for v in names)


def run(root):
    files = list(inventory(root))

    def source(name):
        matches = {
            r["sha256"]: root / r["path"] for r in files if Path(r["path"]).name == name
        }
        if len(matches) != 1:
            raise ValueError(f"Expected one distinct file for {name}")
        return next(iter(matches.values()))

    rows = read(source("Seat Reservations-GP Expiry Dates - Reservation Data.csv"))
    compare_sheet(source("Seat Reservations-GP Expiry Dates.xlsx"), rows)
    pending = list(remaining(rows, read(ROSTERS / "workbook_rows.csv")))
    columns = ["district", "block", "gram_panchayat"]
    table = pq.read_table(
        RELEASE / "sarpanch_rti_reservations.parquet", columns=columns
    )
    published = {key(*(r[c] for c in columns)) for r in table.to_pylist()}
    for row in pending:
        names = key(row["Districtname"], row["SubDistrictname"], row["LBName"])
        row["same_location_in_roster"] = names in published if all(names) else ""

    out = ROOT / "dist/rti-inventory"
    out.mkdir(parents=True, exist_ok=False)
    write(out / "files.csv", files)
    if pending:
        write(out / "pending.csv", pending)
    print(len(files), "files,", len(pending), "workbook rows for review")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    run(parser.parse_args().folder.resolve(strict=True))
