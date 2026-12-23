"""Project the private Reservation Data export onto the public research fields."""

import csv
import hashlib
from pathlib import Path
from sys import argv

from local_elections_maharashtra.build.rti_inventory import FIELDS, read
from local_elections_maharashtra.paths import FETCH_LOG, MANUAL, ROOT

ORIGINAL = "13f8b4f64807163aae4183c92ad78485a57a86701b5ab722e2780d0b13da41b5"
SOURCE = MANUAL / "rti_rosters/reservation_data.csv"


def project(path):
    if hashlib.sha256(path.read_bytes()).hexdigest() != ORIGINAL:
        raise ValueError(
            "Unexpected workbook export. Review its columns before release."
        )
    with SOURCE.open("x", newline="", encoding="utf-8") as stream:
        fields = ["original_row_number", "LBID", "ExpiryYear", *FIELDS]
        writer = csv.DictWriter(stream, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        for number, row in enumerate(read(path), 1):
            writer.writerow(
                dict(original_row_number=number, **{f: row[f] for f in fields[1:]})
            )
    data = SOURCE.read_bytes()
    with FETCH_LOG.open("a", newline="", encoding="utf-8") as log:
        csv.writer(log, lineterminator="\n").writerow(
            [
                SOURCE.relative_to(ROOT),
                "",
                hashlib.sha256(data).hexdigest(),
                len(data),
                "",
                "column projection",
                "",
                "reservation_workbook",
                "",
            ]
        )


if __name__ == "__main__":
    project(Path(argv[1]))
