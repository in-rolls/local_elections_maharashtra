"""Register RTI originals and project dated fields from the verified workbook CSV."""

import argparse
import csv
import hashlib
from collections import Counter
from pathlib import Path

from local_elections_maharashtra.build.rti_inventory import inventory, read
from local_elections_maharashtra.collect.workbook import ORIGINAL, SOURCE
from local_elections_maharashtra.paths import FETCH_LOG, MANUAL, ROOT

TERMS = MANUAL / "rti_rosters/workbook_terms.csv"
REGISTER = MANUAL / "rti_rosters/source_inventory.csv"
COLUMNS = [
    "LBID",
    "ExpiryDate",
    "ExpiryMonth",
    "ExpiryYear",
    "DueExpiryDate",
    "DueExpiryMonth",
    "DueExpiryYear",
    "Remark",
    "Remarks",
    "Reference",
]


def write_source(path, rows, method):
    with path.open("x", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    data = path.read_bytes()
    with FETCH_LOG.open("a", encoding="utf-8", newline="") as stream:
        csv.writer(stream, lineterminator="\n").writerow(
            [
                path.relative_to(ROOT),
                "",
                hashlib.sha256(data).hexdigest(),
                len(data),
                "",
                method,
                "",
                "rti_sources",
                "",
            ]
        )


def original_counts(files, manifest):
    # Only the retained copies have bytes on disk. Count original paths once.
    retained = {item["path"]: item["sha256"] for item in files}
    originals = {}
    for row in read(manifest):
        path, target = row["original_path"], row["retained_path"]
        digest = row["sha256"]
        if not path or path in originals or retained.get(target) != digest:
            raise ValueError(f"Invalid RTI path mapping: {path}")
        originals[path] = digest
    if not retained.items() <= originals.items():
        raise ValueError("Missing retained RTI path")
    return Counter(originals.values())


def project(folder, paths=None):
    files = list(inventory(folder))
    counts = original_counts(files, paths) if paths else None
    unique = {}
    for item in files:
        unique.setdefault(item["sha256"], item)
    rows = read(folder / unique[ORIGINAL]["path"])
    terms = []
    for row, published in zip(rows, read(SOURCE), strict=True):
        number = str(len(terms) + 1)
        if published != dict(
            original_row_number=number,
            **{k: row[k] for k in published if k != "original_row_number"},
        ):
            raise ValueError(f"Workbook differs at row {number}")
        terms.append(dict(original_row_number=number, **{k: row[k] for k in COLUMNS}))
    register = [
        dict(
            sha256=digest,
            filename=Path(r["path"]).name,
            bytes=(folder / r["path"]).stat().st_size,
            pages=r["pages"],
            copies=counts[digest] if counts is not None else r["copies"],
            in_roster_manifest=r["in_document_manifest"],
        )
        for digest, r in sorted(unique.items())
    ]
    if TERMS.exists() or REGISTER.exists():
        raise FileExistsError("Use a staging checkout without either projection")
    write_source(REGISTER, register, "distinct files by SHA-256")
    write_source(TERMS, terms, "column projection")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--paths", type=Path, help="Original-to-retained path CSV")
    args = parser.parse_args()
    project(args.folder, args.paths)
