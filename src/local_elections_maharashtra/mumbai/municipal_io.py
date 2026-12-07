"""Mumbai reservation labels and the published municipal table formats."""

import csv
import json
import pathlib

from local_elections_maharashtra.paths import ROOT

PROVENANCE = [
    "source_path",
    "source_page",
    "source_pdf",
    "source_url",
    "source_capture",
]

RESERVATIONS = {
    "Open": ("NONE", 0),
    "Women": ("NONE", 1),
    "Backward Class": ("BC", 0),
    "Backward Class Women": ("BC", 1),
    "Schedule Caste": ("SC", 0),
    "Schedule Caste Women": ("SC", 1),
    "Scheduled Women": ("SC", 1),
    "Scheduled Tribe": ("ST", 0),
    "Scheduled Tribe Women": ("ST", 1),
    "G": ("NONE", 0),
    "W": ("NONE", 1),
    "OBC": ("BC", 0),
    "OBC-W": ("BC", 1),
    "SC": ("SC", 0),
    "SC-W": ("SC", 1),
    "ST": ("ST", 0),
    "ST-W": ("ST", 1),
}


def label(caste, woman):
    return ("" if caste == "NONE" else caste + " ") + ("Woman" if woman else "Other than Woman")


def source_paths():
    with (ROOT / "data/maharashtra/reference/source_paths.csv").open() as stream:
        return {r["current_path"]: r["historical_path"] for r in csv.DictReader(stream)}


def archived(directory):
    """{filename: (url, capture)} from a harvest manifest, or {} if there is
    none.

    Where a document came from is provenance the rows never carried. A reader
    outside this repository can already see which file and which page a row was
    read from, and has no way at all to get back to the original - the URL sits
    in a manifest beside the PDF and nothing joins them. This is that join,
    done once at parse time.
    """
    manifest = pathlib.Path(directory) / "manifest.csv"
    if not manifest.exists():
        return {}
    with manifest.open(encoding="utf-8") as fh:
        return {r["file"]: (r.get("url", ""), r.get("wayback_timestamp", "")) for r in csv.DictReader(fh)}


def write(rows, stem, columns):
    """Write rows to <stem>.csv and <stem>.jsonl. Returns the two paths."""
    stem = pathlib.Path(stem)
    stem.parent.mkdir(parents=True, exist_ok=True)
    original = source_paths()
    rows = [
        dict(row, source_path=original.get(row["source_path"], row["source_path"])) if row.get("source_path") else row
        for row in rows
    ]
    columns = list(columns) + [c for c in PROVENANCE if c not in columns]

    csv_path = stem.with_suffix(".csv")
    with csv_path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=columns, extrasaction="ignore", lineterminator="\n")
        writer.writeheader()
        for row in rows:
            writer.writerow({c: row.get(c, "") for c in columns})

    jsonl_path = stem.with_suffix(".jsonl")
    with jsonl_path.open("w", encoding="utf-8") as fh:
        for row in rows:
            fh.write(json.dumps({c: row.get(c, "") for c in columns}, ensure_ascii=False) + "\n")

    return csv_path, jsonl_path


class Report:
    """Collects check results and decides the exit status.

    `hard=False` records a warning: real information, but not a reason to fail a
    build. Anything that means the shipped data is wrong should be hard.
    """

    def __init__(self, title):
        self.failed = 0
        self.warned = 0
        print(f"\n=== {title} ===\n")

    def check(self, ok, label, detail="", hard=True):
        if ok:
            status = "PASS"
        elif hard:
            status = "FAIL"
            self.failed += 1
        else:
            status = "WARN"
            self.warned += 1
        print(f"  [{status}] {label}" + (f" - {detail}" if detail else ""))
        return ok

    def info(self, label, detail=""):
        print(f"  [INFO] {label}" + (f" - {detail}" if detail else ""))

    def section(self, name):
        print(f"\n{name}")

    def finish(self):
        verdict = "FAILED" if self.failed else "OK"
        print(f"\n{verdict}: {self.failed} hard, {self.warned} warning(s)\n")
        return 1 if self.failed else 0


def validate_slice(report, rows, year, expected, key):
    report.check(len(rows) == expected, f"{year}: expected ward count")
    report.check(len({tuple(row[k] for k in key) for row in rows}) == expected, "Unique ward keys")
    paths = {v: k for k, v in source_paths().items()}
    for row in rows:
        if (row["state"], row["year"], row["tier"]) != ("Maharashtra", year, "ulb_ward"):
            raise ValueError(f"Incorrect slice: {row['ward_no']}")
        caste, woman = row["caste_reservation"], row["woman_reserved"]
        if caste not in {"SC", "ST", "BC", "NONE"} or woman not in {"0", "1"} or row["reservation"] != label(caste, woman == "1"):
            raise ValueError(f"Invalid reservation for ward {row['ward_no']}")
        path = ROOT / paths.get(row["source_path"], row["source_path"])
        if not path.is_file():
            raise FileNotFoundError(path)
