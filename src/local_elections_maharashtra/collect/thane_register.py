"""Keep only the five nonpersonal election columns from the Thane register."""

import csv
import hashlib
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path
from sys import argv

from local_elections_maharashtra.paths import MANUAL

SHA = "f0825f7e087650e323aff87366b27158ac989f010cb71c81ff6085e3f9e346cb"
PUBLIC = MANUAL / "thane_2017_register.csv"
NS = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"


def extract(source):
    if hashlib.sha256(source.read_bytes()).hexdigest() != SHA:
        raise ValueError("Wrong Thane register")
    with zipfile.ZipFile(source) as z:
        doc = ET.fromstring(z.read("word/document.xml"))
    for i, table in enumerate(doc.iter(NS + "tbl"), 1):
        for j, row in enumerate(table.findall(NS + "tr"), 1):
            columns = row.findall(NS + "tc")
            if len(columns) == 1 or (i < 3 and j <= 2):
                continue
            if len(columns) != 10:
                raise ValueError((i, j))
            fields = [
                " ".join("".join(el.text or "" for el in cell.iter(NS + "t")).split())
                for cell in columns[3:8]
            ]
            if any(fields):
                yield (SHA, i, j, *fields)


if __name__ == "__main__":
    rows = list(extract(Path(argv[1])))
    if len(rows) != 159:
        raise ValueError("Check Thane row count")
    with PUBLIC.open("x", encoding="utf-8", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(
            "original_sha256 original_table source_table_row "
            "constituency_raw election_date_raw formation_date_raw "
            "term_start_raw party_raw".split()
        )
        writer.writerows(rows)
