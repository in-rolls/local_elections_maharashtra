"""Read the manually transcribed schedules, retaining each listed member."""

import csv
import hashlib

import pyarrow as pa

from local_elections_maharashtra.paths import FETCH_LOG, MANUAL, RAW, ROOT

PDF = RAW / "rti/majalgaon_2018_wards_redacted.pdf"
READINGS = MANUAL / "majalgaon_2018.csv"


EARLY_PDF = RAW / "rti/majalgaon_2017_wards_redacted.pdf"


def reservations():
    yield from _schedule(
        2017,
        EARLY_PDF,
        MANUAL / "majalgaon_2017.csv",
        2,
        [30] + [35] * 10 + [32] + [35] * 9 + [25],
    )
    yield from _schedule(2018, PDF, READINGS, 23, [5, 35, 35, 13])


def _schedule(year, pdf, readings, start, counts):
    with FETCH_LOG.open(encoding="utf-8", newline="") as f:
        hashes = {r["path"]: r["sha256"] for r in csv.DictReader(f)}
    for p in (pdf, readings):
        if (
            hashes[p.relative_to(ROOT).as_posix()]
            != hashlib.sha256(p.read_bytes()).hexdigest()
        ):
            raise ValueError(f"Changed Majalgaon input: {p}")
    with readings.open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    positions = [
        (p, i) for p, count in enumerate(counts, start) for i in range(1, count + 1)
    ]
    result = []
    current = None
    for r, (page, i) in zip(rows, positions, strict=True):
        if (int(r["original_page"]), int(r["row_on_page"])) != (page, i):
            raise ValueError("Check the printed position in the Majalgaon schedule")
        date = "27/02/2018"
        if year == 2017:
            date = "07/10/2017" if (page, i) < (13, 23) else "27/12/2017"
            if r["schedule_date_raw"] != date:
                raise ValueError("Check the December heading on page 13")
        key = (date, r["gp_number"], r["gram_panchayat"])
        if r["office"] == "gp_head" and not r["ward"]:
            current = key
            continue
        if key != current:
            raise ValueError("Ward does not match the preceding council heading")
        if r["office"] != "gp_ward" or not r["ward"].isdecimal():
            raise ValueError("Expected a numbered GP ward")
        if r["category"] not in {"GEN", "BCC", "SC", "ST"} or r["women"] not in {
            "0",
            "1",
        }:
            raise ValueError("Unexpected Majalgaon category")
        result.append(
            dict(
                year=year,
                district="Beed",
                block="Majalgaon",
                gram_panchayat=r["gram_panchayat"],
                gp_number=int(r["gp_number"]),
                ward_number=int(r["ward"]),
                reserved_caste_local=r["category"],
                reserved_woman=int(r["women"]),
                schedule_date_raw=date,
                original_page=page,
                source_page=page - start + 1,
                source_table_row=i,
                source_path=pdf.relative_to(ROOT).as_posix(),
                source_sha256=hashes[pdf.relative_to(ROOT).as_posix()],
            )
        )
    yield pdf, str(year), "gp_ward_reservations", pa.Table.from_pylist(result)
