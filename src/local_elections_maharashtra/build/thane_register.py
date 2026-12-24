"""Keep the register independent of the reservation gazette."""

import csv
from datetime import datetime

import pyarrow as pa

from local_elections_maharashtra.collect.thane_register import PUBLIC, SHA


def tables():
    groups = {"zp_member": [], "block_member": []}
    with PUBLIC.open(encoding="utf-8") as f:
        for row in csv.DictReader(f):
            if row["original_sha256"] != SHA or row["original_table"] not in {
                "1",
                "2",
                "3",
            }:
                raise ValueError(row)
            tier = "zp_member" if row["original_table"] == "1" else "block_member"
            election = datetime.strptime(row["election_date_raw"], "%d/%m/%Y")
            start = datetime.strptime(row["term_start_raw"], "%d/%m/%Y")
            groups[tier].append(
                dict(
                    **row,
                    year=election.year,
                    district="Thane",
                    constituency_number=int(row["constituency_raw"].split("-", 1)[0]),
                    term_before_election=start < election,
                )
            )
    for tier, rows in groups.items():
        stop = 54 if tier == "zp_member" else 107
        if sorted(r["constituency_number"] for r in rows) != list(range(1, stop)):
            raise ValueError(tier)
        yield PUBLIC, "2017", tier + "_officeholders", pa.Table.from_pylist(rows)
