"""Project pinned source data onto Maharashtra council names and dates."""

import argparse
import csv
import hashlib
import io
import subprocess
from collections import Counter
from pathlib import Path

import openpyxl
import pandas as pd

from local_elections_maharashtra.paths import FETCH_LOG, MANUAL, ROOT

LGD = "e1042d9261256ed8d217b8c12dc76b4a35d1b6ed"
PANEL = "13b5464910a76ba7ecd083081b0e3582de93ca44"
WORKBOOK = "74310a5dc838446e78bcca36ca41969986fac11ab775294bbe5dc66f51adb3d9"
MAPPING = "1768b2af9dc96fd4eb97994cae106202062bdea88cd1a3ecac55bfec0206cbd1"


def project(workbook, siblings):
    if hashlib.sha256(workbook.read_bytes()).hexdigest() != WORKBOOK:
        raise ValueError("Unexpected reservation workbook")
    book = openpyxl.load_workbook(workbook, read_only=True, data_only=True)
    try:
        names = book["2021 Reservations"].iter_rows(
            min_col=21, max_col=21, values_only=True
        )
        if next(names) != ("2021 OG list",):
            raise ValueError("Check the 2021 list header")
        counts = Counter(n for n, in names if n)
    finally:
        book.close()
    labels = pd.DataFrame(sorted(counts.items()), columns=["name_raw", "occurrences"])
    data = subprocess.check_output(
        [
            "git",
            "-C",
            str(siblings / "lgd"),
            "show",
            f"{LGD}:data/release/lgd_gp_lifecycle.parquet",
        ]
    )
    life = pd.read_parquet(
        io.BytesIO(data),
        filters=[("state_code", "=", "27")],
        columns=[
            "lgd_gp_code",
            "district_name",
            "block_name",
            "gp_name",
            "first_event_date",
            "created_date",
        ],
    )
    mapping = siblings / "village_gp_panel/data/release/village_gp_panel.parquet"
    with mapping.open("rb") as stream:
        if hashlib.file_digest(stream, "sha256").hexdigest() != MAPPING:
            raise ValueError("Unexpected village_gp_panel build")
    panel = pd.read_parquet(
        mapping,
        filters=[("state_code", "=", "27"), ("year", "=", 2022)],
        columns=[
            "lgd_gp_code",
            "snapshot_date",
            "district_name",
            "block_name",
            "gp_name",
        ],
    ).drop_duplicates()
    return {
        "names_2021": (labels, ""),
        "gp_lifecycle": (
            life,
            f"https://github.com/in-rolls/lgd/blob/{LGD}/"
            "data/release/lgd_gp_lifecycle.parquet",
        ),
        "gp_feb2022": (
            panel,
            f"https://github.com/in-rolls/village_gp_panel/blob/{PANEL}/"
            "scripts/build_lgd_panel.py",
        ),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("workbook", type=Path)
    parser.add_argument("siblings", type=Path)
    args = parser.parse_args()
    extracts = project(args.workbook, args.siblings)
    records = []
    for name, (frame, url) in extracts.items():
        path = MANUAL / f"{name}.csv"
        data = frame.to_csv(index=False, lineterminator="\n").encode()
        if path.exists() and path.read_bytes() != data:
            raise ValueError(f"Changed extract: {path}")
        records.append((path, data, url))
    with FETCH_LOG.open() as stream:
        logged = {r["path"]: r["sha256"] for r in csv.DictReader(stream)}
    with FETCH_LOG.open("a", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        for path, data, url in records:
            name = path.relative_to(ROOT).as_posix()
            digest = hashlib.sha256(data).hexdigest()
            if name in logged and logged[name] != digest:
                raise ValueError(f"Changed logged input: {path}")
            if not path.exists():
                path.write_bytes(data)
            if name not in logged:
                writer.writerow(
                    [
                        name,
                        url,
                        digest,
                        len(data),
                        "",
                        "projection",
                        "",
                        "gp_history",
                        "",
                    ]
                )


if __name__ == "__main__":
    main()
