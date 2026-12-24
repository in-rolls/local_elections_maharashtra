"""Extract only numbered councils and categories from the reviewed private sheets."""

import csv
import hashlib
from pathlib import Path
from sys import argv

import openpyxl

from local_elections_maharashtra.paths import MANUAL

SOURCES = {
    "ee69aa579d8259d957a9bb6a9ed43a4da9f174c19dd104536264b07931eab973": 482,
    "4cde4042e99090425f229fcd8c7809482f5ac5030dfed5acdb12f1b70ddc15a4": 422,
}
PUBLIC = MANUAL / "gondia_categories.csv"


def extract(path):
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    if digest not in SOURCES:
        raise ValueError("Unreviewed source")
    book = openpyxl.load_workbook(path, data_only=True)
    rows = []
    for sheet in list(book)[:8]:
        serial = 0
        for n, row in enumerate(sheet.values, 1):
            if not str(row[0]).isdecimal():
                continue
            serial += 1
            if serial == 1:
                header = sheet[n - 1]
                if header[3].value != "ÝÖÏÖ´Ö¯ÖÓ“ÖÖµÖŸÖß“Öê ®ÖÖ¾Ö":
                    raise ValueError(sheet.title)
                (col,) = [
                    k
                    for k in (5, 7)
                    if k < len(header) and header[k].value == "¯ÖÏ¾ÖÝÖÔ"
                ]
            if row[0] != serial:
                raise ValueError(sheet.title)
            rows.append(
                (
                    digest,
                    sheet.title,
                    n,
                    serial,
                    row[3],
                    "H" if col == 7 else "F",
                    row[col],
                )
            )
    if len(rows) != SOURCES[digest]:
        raise ValueError("Review source coverage")
    return rows


if __name__ == "__main__":
    files = {
        hashlib.sha256(Path(p).read_bytes()).hexdigest(): Path(p) for p in argv[1:]
    }
    data = [row for digest in SOURCES for row in extract(files[digest])]
    with PUBLIC.open("x", encoding="utf-8", newline="") as f:
        writer = csv.writer(f, quoting=csv.QUOTE_ALL, lineterminator="\n")
        writer.writerow(
            "sha256 sheet row serial council_raw category_column category_raw".split()
        )
        writer.writerows(data)
