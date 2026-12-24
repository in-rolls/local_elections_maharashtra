"""Map printed serials to their source pages, preserving breaks in the scans."""

import csv
import hashlib

import pyarrow as pa

from local_elections_maharashtra.collect import buldhana, ratnagiri
from local_elections_maharashtra.paths import FETCH_LOG, MANUAL, ROOT

# First table page and data row counts. Cover notices occupy pages 4 and 17.
RATNAGIRI = {
    1997: (1, [7, 34, 17]),
    2002: (5, [13, 13, 13, 13, 5]),
    2007: (10, [4, 19, 22, 12]),
    2012: (14, [3, 36, 18]),
    2017: (18, [28, 21, 6]),
}


def readings(source, name):
    manual = MANUAL / name
    with FETCH_LOG.open(encoding="utf-8") as f:
        hashes = {ROOT / r["path"]: r["sha256"] for r in csv.DictReader(f)}
    for path in (source.PDF, manual):
        if hashlib.sha256(path.read_bytes()).hexdigest() != hashes[path]:
            raise ValueError(f"Changed gazette input: {path}")
    with (MANUAL / "rti_rosters/source_inventory.csv").open(encoding="utf-8") as f:
        if source.ORIGINAL not in {r["sha256"] for r in csv.DictReader(f)}:
            raise ValueError("Missing original in the inventory")
    with manual.open(encoding="utf-8") as f:
        for r in csv.DictReader(f):
            yield r, dict(
                source_path=source.PDF.relative_to(ROOT).as_posix(),
                source_sha256=hashes[source.PDF],
                source_table_row=int(r["source_table_row"]),
                **(
                    {"gp_number": int(r["gp_number"])}
                    if "gp_number" in r
                    else {"constituency_number": int(r["constituency_number"])}
                ),
            )


def positions(start, counts):
    for page, count in enumerate(counts, start):
        for row in range(1, count + 1):
            yield page, row


def seats():
    rows = readings(ratnagiri, "ratnagiri_zp_seats.csv")
    tables = {}
    for year, (start, counts) in RATNAGIRI.items():
        result = []
        for number, (page, line) in enumerate(positions(start, counts), 1):
            r, fields = next(rows)
            if (
                int(r["year"]),
                int(r["original_page"]),
                fields["source_table_row"],
                fields["constituency_number"],
            ) != (year, page, line, number):
                raise ValueError(r)
            result.append(
                dict(
                    **fields,
                    year=year,
                    district="Ratnagiri",
                    block=r["block"],
                    original_page=page,
                    source_page=page,
                    constituency_name_mr=r["constituency_name_mr"] or None,
                )
            )
        tables[str(year)] = pa.Table.from_pylist(result)
    if next(rows, None) is not None:
        raise ValueError("Extra Ratnagiri readings")
    return tables


def reservations():
    rows = readings(buldhana, "buldhana_2017.csv")
    tables = {}
    for tier, start, counts in [
        ("zp_member", 29, [4, 18, 20, 14, 4]),
        ("block_member", 33, [5, 17, 18, 18, 20, 18, 8]),
    ]:
        result = []
        for number, (page, line) in enumerate(positions(start, counts), 1):
            # Both offices share page 33. Page 39 resumes at 113 after 96.
            if tier == "block_member" and page == 33:
                line += 4
            if page == 39:
                number += 16
            r, fields = next(rows)
            if (
                r["tier"],
                int(r["original_page"]),
                fields["source_table_row"],
                fields["constituency_number"],
            ) != (tier, page, line, number):
                raise ValueError(r)
            if r["category"] not in {"SC", "ST", "BCC", "GEN"} or r["women"] not in {
                "0",
                "1",
            }:
                raise ValueError(r)
            result.append(
                dict(
                    **fields,
                    year=2017,
                    district="Buldhana",
                    source_page=page - 28,
                    reserved_caste_local=r["category"],
                    reserved_woman=int(r["women"]),
                )
            )
        tables[tier] = pa.Table.from_pylist(result)
    if next(rows, None) is not None:
        raise ValueError("Extra Buldhana readings")
    return tables


def wards():
    from local_elections_maharashtra.collect import hinganghat

    counts = [
        29,
        31,
        18,
        34,
        32,
        16,
        16,
        8,
        16,
        28,
        28,
        26,
        26,
        26,
        28,
        27,
        26,
        26,
        24,
        24,
        26,
        30,
        26,
        24,
        32,
        26,
        8,
    ]
    rows = readings(hinganghat, "wardha_wards.csv")
    tables = {}
    for (page, line), (r, fields) in zip(positions(2, counts), rows, strict=True):
        year = 2015 if page < 4 else 2017 if page < 8 else 2018 if page < 10 else 2019
        if (int(r["year"]), int(r["original_page"]), fields["source_table_row"]) != (
            year,
            page,
            line,
        ):
            raise ValueError(r)
        gp = fields.pop("gp_number")
        if r["office"] == "gp_head" and not r["ward"]:
            continue
        if r["office"] != "gp_ward" or r["category"] not in {
            "GEN",
            "SC",
            "ST",
            "BCC",
            "",
        }:
            raise ValueError(r)
        if (r["category"] == "") != (r["women"] == "") or r["women"] not in {
            "",
            "0",
            "1",
        }:
            raise ValueError(r)
        tables.setdefault(str(year), []).append(
            dict(
                **fields,
                year=year,
                district="Wardha",
                block=r["block"],
                gram_panchayat=r["gram_panchayat"],
                gp_number=gp,
                ward_number=int(r["ward"]) if r["ward"] else None,
                reserved_caste_local=r["category"] or None,
                reserved_woman=int(r["women"]) if r["women"] else None,
                election_type=r["election_type"],
                vacancy_explicit=int(r["vacancy_explicit"]),
                original_page=page,
                source_page=page - 1,
            )
        )
    return {year: pa.Table.from_pylist(rows) for year, rows in tables.items()}
