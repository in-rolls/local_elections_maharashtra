"""Read the manually transcribed February schedule, retaining each listed member."""

import csv
import hashlib

import pyarrow as pa

from local_elections_maharashtra.paths import FETCH_LOG, MANUAL, RAW, ROOT

PDF = RAW / "rti/majalgaon_2018_wards_redacted.pdf"
READINGS = MANUAL / "majalgaon_2018.csv"


def reservations():
    with FETCH_LOG.open(encoding="utf-8", newline="") as f:
        hashes = {r["path"]: r["sha256"] for r in csv.DictReader(f)}
    for p in (PDF, READINGS):
        if (
            hashes[p.relative_to(ROOT).as_posix()]
            != hashlib.sha256(p.read_bytes()).hexdigest()
        ):
            raise ValueError(f"Changed Majalgaon input: {p}")
    with READINGS.open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    positions = [
        (p, i)
        for p, count in enumerate((5, 35, 35, 13), 23)
        for i in range(1, count + 1)
    ]
    result = []
    for r, (page, i) in zip(rows, positions, strict=True):
        if (int(r["original_page"]), int(r["row_on_page"])) != (page, i):
            raise ValueError("Check the printed position in the February schedule")
        if r["office"] == "gp_head" and not r["ward"]:
            continue
        if r["office"] != "gp_ward" or not r["ward"].isdecimal():
            raise ValueError("Expected a numbered GP ward")
        if r["category"] not in {"GEN", "BCC", "SC"} or r["women"] not in {"0", "1"}:
            raise ValueError("Unexpected Majalgaon category")
        result.append(
            dict(
                year=2018,
                district="Beed",
                block="Majalgaon",
                gram_panchayat=r["gram_panchayat"],
                gp_number=int(r["gp_number"]),
                ward_number=int(r["ward"]),
                reserved_caste_local=r["category"],
                reserved_woman=int(r["women"]),
                schedule_date_raw="27/02/2018",
                original_page=page,
                source_page=page - 22,
                source_table_row=i,
                source_path=PDF.relative_to(ROOT).as_posix(),
                source_sha256=hashes[PDF.relative_to(ROOT).as_posix()],
            )
        )
    yield PDF, "2018", "gp_ward_reservations", pa.Table.from_pylist(result)
