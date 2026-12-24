"""Pair the 2012 district notice with the independent elected-seat register."""

import csv
import hashlib

import pyarrow as pa

from local_elections_maharashtra.paths import FETCH_LOG, MANUAL, RAW, ROOT

SEATS = RAW / "rti/hingoli_2012_seats_redacted.pdf"
NOTICE = RAW / "rti/hingoli_2012_reservations_tables.pdf"


def read(path):
    with path.open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def tables():
    hashes = {ROOT / r["path"]: r["sha256"] for r in read(FETCH_LOG)}
    seats = MANUAL / "hingoli_2012_seats.csv"
    notices = MANUAL / "hingoli_2012_reservations.csv"
    for path in (SEATS, NOTICE, seats, notices):
        if hashlib.sha256(path.read_bytes()).hexdigest() != hashes[path]:
            raise ValueError(f"Changed Hingoli input: {path}")

    def receipt(row, path, page):
        return dict(
            year=2012,
            district="Hingoli",
            constituency_number=int(row["constituency_number"]),
            source_path=path.relative_to(ROOT).as_posix(),
            source_sha256=hashes[path],
            source_page=page,
            source_table_row=int(row["source_table_row"]),
        )

    register = {"zp_member": {}, "block_member": {}}
    for row in read(seats):
        page = int(row["original_page"])
        tier = row["tier"]
        number = int(row["constituency_number"])
        if number != 1 + len(register[tier]) or (page < 7) != (tier == "zp_member"):
            raise ValueError(row)
        register[tier][number] = dict(
            **receipt(row, SEATS, page - 2),
            original_page=page,
            block=row["block"],
            constituency_name_mr=row["constituency_name_mr"] or None,
        )
    for tier, size in [("zp_member", 50), ("block_member", 100)]:
        if len(register[tier]) != size:
            raise ValueError(tier)
        yield SEATS, "2012", tier + "_seats", pa.Table.from_pylist(
            list(register[tier].values())
        )
    result = []
    for row in read(notices):
        seat = register["zp_member"][int(row["constituency_number"])]
        if row["category"] not in {"SC", "ST", "GEN", "BCC"} or row["women"] not in {
            "0",
            "1",
        }:
            raise ValueError(row)
        result.append(
            dict(
                **receipt(row, NOTICE, int(row["source_page"])),
                block=seat["block"],
                reserved_caste_local=row["category"],
                reserved_woman=int(row["women"]),
                seat_source_page=seat["source_page"],
            )
        )
    if sorted(r["constituency_number"] for r in result) != sorted(
        set(register["zp_member"]) - {18}
    ):
        raise ValueError("Check the gap in the reservation schedule")
    yield NOTICE, "2012", "zp_member_reservations", pa.Table.from_pylist(result)


INVENTORY = MANUAL / "rti_rosters/source_inventory.csv"


def divisions():
    """Read the two series independently. Division numbers can change between them."""
    hashes = {ROOT / r["path"]: r["sha256"] for r in read(FETCH_LOG)}
    for kind in ("seats", "reservations"):
        path = MANUAL / f"hingoli_division_{kind}.csv"
        if hashlib.sha256(path.read_bytes()).hexdigest() != hashes[path]:
            raise ValueError(path)
        records = read(path)
        for year, total, omitted in [
            (2002, 50, {7, 8, 9}),
            (2007, 50, {5}),
            (2017, 52, set()),
        ]:
            suffix = "seats_redacted" if kind == "seats" else "reservations_tables"
            pdf = RAW / f"rti/hingoli_{year}_{suffix}.pdf"
            if hashlib.sha256(pdf.read_bytes()).hexdigest() != hashes[pdf]:
                raise ValueError(pdf)
            rows = []
            for r in records:
                if int(r["year"]) != year:
                    continue
                page = int(r["source_page"])
                row = dict(
                    year=year,
                    district="Hingoli",
                    constituency_number=int(r["constituency_number"]),
                    source_page=page,
                    source_table_row=int(r["source_table_row"]),
                    source_path=pdf.relative_to(ROOT).as_posix(),
                    source_sha256=hashes[pdf],
                )
                if kind == "seats":
                    row.update(
                        original_page=page + 1,
                        constituency_name_mr=r["constituency_name_mr"] or None,
                    )
                else:
                    if r["category"] not in {"GEN", "ST", "SC", "BCC"} or r[
                        "women"
                    ] not in {"0", "1"}:
                        raise ValueError(r)
                    row.update(
                        block=r["block"],
                        reserved_caste_local=r["category"],
                        reserved_woman=int(r["women"]),
                        review_note=r["review_note"] or None,
                    )
                rows.append(row)
            expected = set(range(1, total + 1))
            if kind == "reservations":
                expected -= omitted
            if [r["constituency_number"] for r in rows] != sorted(expected):
                raise ValueError(f"Review {year} {kind}")
            yield pdf, str(year), "zp_member_" + kind, pa.Table.from_pylist(rows)


def block_seats():
    """Read block divisions separately from district seats with the same numbers."""
    hashes = {ROOT / r["path"]: r["sha256"] for r in read(FETCH_LOG)}
    path = MANUAL / "hingoli_block_seats.csv"
    if hashlib.sha256(path.read_bytes()).hexdigest() != hashes[path]:
        raise ValueError(path)
    records = read(path)
    for year, first, size in [(2002, 6, 100), (2007, 5, 100), (2017, 4, 104)]:
        pdf = RAW / f"rti/hingoli_{year}_blocks_redacted.pdf"
        if hashlib.sha256(pdf.read_bytes()).hexdigest() != hashes[pdf]:
            raise ValueError(pdf)
        rows = []
        for r in records:
            if int(r["year"]) != year:
                continue
            page = int(r["original_page"])
            rows.append(
                dict(
                    year=year,
                    district="Hingoli",
                    block=r["block"],
                    constituency_number=int(r["constituency_number"]),
                    constituency_name_mr=r["constituency_name_mr"] or None,
                    original_page=page,
                    source_page=page - first + 1,
                    source_table_row=int(r["source_table_row"]),
                    source_path=pdf.relative_to(ROOT).as_posix(),
                    source_sha256=hashes[pdf],
                )
            )
        if [r["constituency_number"] for r in rows] != list(range(1, size + 1)):
            raise ValueError(year)
        yield pdf, str(year), "block_member_seats", pa.Table.from_pylist(rows)
