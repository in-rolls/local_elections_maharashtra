"""Inventory a private RTI folder and isolate unreviewed sarpanch workbook rows."""

import argparse
import csv
import hashlib
import re
import subprocess
from collections import Counter, defaultdict
from pathlib import Path

import openpyxl
import pyarrow.parquet as pq

from local_elections_maharashtra.build.rosters import TERMS, read_typed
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


def workbook_key(row):
    return key(row["Districtname"], row["SubDistrictname"], row["LBName"])


def result_index(results):
    index = defaultdict(list)
    for event in results:
        year = event["year"]
        if event["election_type"] != "General Election" or year is None:
            continue
        # The 2020 boundary is ambiguous between the draw and the election.
        if 2017 <= year <= 2019:
            period = "2015-20"
        elif 2021 <= year <= 2024:
            period = "2021-25"
        else:
            continue
        place = key(event["district"], event["block"], event["gram_panchayat"])
        index[place, period].append(event)
    return index


def compare_cells(pending, workbook, roster, results):
    published = defaultdict(set)
    for item in roster:
        for name in (item["gram_panchayat"], item["gram_panchayat_devanagari"]):
            if name:
                published[key(item["district"], item["block"], name)].add(
                    item["roster_year"]
                )
    frequencies = Counter(map(workbook_key, workbook))
    index = result_index(results)
    for row in pending:
        place = workbook_key(row)
        local = key(*place[:2], row["LBName_LL"])
        years = set()
        for location in (place, local):
            if all(location):
                years.update(published.get(location, ()))
        for period in PERIODS:
            if not row[period].strip():
                continue
            typed = read_typed(row[period])
            matches = index.get((place, period), [])
            event = {}
            other_agrees = ""
            if typed[0] is None:
                status = "unparsed"
            elif period not in ("2015-20", "2021-25"):
                status = "outside_sec_years"
            elif not all(place):
                status = "missing_location"
            elif frequencies[place] != 1 or len(matches) > 1:
                status = "ambiguous"
            elif not matches:
                status = "no_match"
            else:
                event = matches[0]
                observed = event["reserved_caste"], event["reserved_woman"]
                if None in observed:
                    status = "incomplete_sec"
                else:
                    status = "agree" if typed == observed else "disagree"
                    other = "2015-20" if period == "2021-25" else "2021-25"
                    alternative = read_typed(row[other])
                    if alternative[0] is not None:
                        other_agrees = alternative == observed
            yield {
                "original_row_number": row["original_row_number"],
                **{k: row[k] for k in LOCATION},
                "workbook_column": period,
                "value_raw": row[period],
                "roster_years_at_location": " ".join(map(str, sorted(years))),
                "same_roster_round": (
                    TERMS[period] in years if all(place) or all(local) else ""
                ),
                "sec_check": status,
                "seat_event_id": event.get("seat_event_id", ""),
                "year": event.get("year", ""),
                "reserved_raw": event.get("reserved_raw", ""),
                "other_period_agrees": other_agrees,
            }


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
    roster = pq.read_table(
        RELEASE / "sarpanch_rti_reservations.parquet",
        filters=[("provenance_level", "=", "document")],
        columns=[
            "district",
            "block",
            "gram_panchayat",
            "gram_panchayat_devanagari",
            "roster_year",
        ],
    )
    results = pq.read_table(
        RELEASE / "sarpanch_results.parquet",
        columns=[
            "district",
            "block",
            "gram_panchayat",
            "seat_event_id",
            "year",
            "election_type",
            "reserved_raw",
            "reserved_caste",
            "reserved_woman",
        ],
    )
    checks = list(compare_cells(pending, rows, roster.to_pylist(), results.to_pylist()))

    out = ROOT / "dist/rti-inventory"
    out.mkdir(parents=True, exist_ok=False)
    write(out / "files.csv", files)
    if pending:
        write(out / "pending.csv", pending)
        write(out / "checks.csv", checks)
    print(len(files), "files,", len(pending), "workbook rows for review")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    run(parser.parse_args().folder.resolve(strict=True))
