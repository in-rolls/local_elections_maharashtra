"""Register RTI originals and project dated fields from the verified workbook CSV."""

import csv
import hashlib
from pathlib import Path
from sys import argv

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


def project(folder):
    files = list(inventory(folder))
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
            copies=r["copies"],
            in_roster_manifest=r["in_document_manifest"],
        )
        for digest, r in sorted(unique.items())
    ]
    if TERMS.exists() or REGISTER.exists():
        raise FileExistsError("Use a staging checkout without either projection")
    write_source(REGISTER, register, "distinct files by SHA-256")
    write_source(TERMS, terms, "column projection")


if __name__ == "__main__":
    project(Path(argv[1]))
