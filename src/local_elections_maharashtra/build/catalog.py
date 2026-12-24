"""Publish year-first views of the election tables without recoding raw fields."""

import csv
import hashlib
from itertools import chain

import pyarrow as pa
import pyarrow.compute as pc
import pyarrow.parquet as pq

from local_elections_maharashtra.build import (
    gazettes,
    hingoli,
    loha,
    majalgaon,
    thane_register,
)
from local_elections_maharashtra.build.kolhapur import append_kolhapur
from local_elections_maharashtra.build.thane import reservations
from local_elections_maharashtra.collect import hinganghat, ratnagiri
from local_elections_maharashtra.paths import DATA, RELEASE

MUMBAI = DATA / "maharashtra/release"
OFFICE = "municipal_corporation_ward"


def tables():
    # Shared year files retain district and PDF identifiers on each row.
    thane, block = reservations()
    district_seats = gazettes.seats()
    labels = gazettes.reservations()
    yield ratnagiri.PDF, "1997", "zp_member_seats", district_seats.pop("1997")
    block_table = append_kolhapur(block[3], "block_member")
    yield hingoli.INVENTORY, "2017", block[2], pa.concat_tables(
        [block_table, labels["block_member"]], promote_options="default"
    )
    for source, year, stem, table in chain(hingoli.divisions(), hingoli.tables()):
        if (year, stem) == ("2017", "zp_member_reservations"):
            source = hingoli.INVENTORY
            table = pa.concat_tables([thane[3], table], promote_options="default")
            table = append_kolhapur(table, "zp_member")
            table = pa.concat_tables(
                [table, labels["zp_member"]], promote_options="default"
            )
        elif stem == "zp_member_seats":
            source = hingoli.INVENTORY
            table = pa.concat_tables(
                [table, district_seats.pop(year)], promote_options="default"
            )
        yield source, year, stem, table
    if district_seats:
        raise ValueError("Unpublished Ratnagiri rounds")
    wardha = gazettes.wards()
    for _, year, stem, table in majalgaon.reservations():
        yield hingoli.INVENTORY, year, stem, pa.concat_tables(
            [table, wardha.pop(year)], promote_options="default"
        )
    for year, table in wardha.items():
        yield hinganghat.PDF, year, "gp_ward_reservations", table
    yield from loha.reservations()
    yield from hingoli.block_seats()
    yield from thane_register.tables()
    for kind in ("results", "candidates"):
        source = RELEASE / f"sarpanch_{kind}.parquet"
        table = pq.read_table(source)
        missing = table["year"].null_count
        if missing != (9 if kind == "results" else 0):
            raise ValueError(f"Review {missing} undated {kind} before publishing")
        for year in table["year"].drop_null().unique().to_pylist():
            yield source, str(year), f"gp_head_{kind}", table.filter(
                pc.equal(table["year"], year)
            )

    for kind, years in {
        "candidates": [1997, 2002, 2012, 2017],
        "seats": [2007],
        "winners": [2026],
        "results": [2012, 2017],
    }.items():
        for year in years:
            if kind == "results":
                source = MUMBAI / f"ulb_ward_{year}.csv"
            else:
                source = MUMBAI / f"mumbai/bmc_{kind}_{year}.csv"
            # Preserve blank cells, leading zeros and printed values in the BMC exports.
            with source.open(encoding="utf-8-sig", newline="") as stream:
                table = pa.Table.from_pylist(list(csv.DictReader(stream)))
            if set(table["year"].to_pylist()) != {str(year)}:
                raise ValueError(f"Unexpected election year in {source}")
            yield source, str(year), f"{OFFICE}_{kind}", table

    for name, folder, stem in [
        ("sarpanch_rti_reservations", "historical", "gp_head_reservations"),
        ("gp_link_candidates", "linkage", "gp_head_link_candidates"),
    ]:
        source = RELEASE / f"{name}.parquet"
        yield source, folder, stem, pq.read_table(source)


def build():
    rows = []
    for source, folder, stem, table in tables():
        path = RELEASE / folder / f"{stem}.parquet"
        path.parent.mkdir(exist_ok=True)
        prefix, body, tier = next(
            item
            for item in [
                ("gp_head", "gram_panchayat", "gp_head"),
                ("gp_ward", "gram_panchayat", "gp_ward"),
                (OFFICE, "municipal_corporation", "ulb_ward"),
                ("block_member", "panchayat_samiti", "block_member"),
                ("zp_member", "zilla_parishad", "zp_member"),
            ]
            if stem.startswith(item[0] + "_")
        )
        metadata = dict(
            state="Maharashtra",
            body_type=body,
            tier=tier,
            record_type=stem.removeprefix(prefix + "_").removesuffix("s"),
        )
        for name, value in metadata.items():
            if name not in table.column_names:
                table = table.append_column(name, pa.repeat(value, len(table)))
            elif table[name].unique().to_pylist() != [value]:
                raise ValueError(f"Unexpected {name} in {source}")
        pq.write_table(table, path)
        if not pq.read_table(path).equals(table):
            raise ValueError(f"Changed cells in {path}")
        if source == hingoli.INVENTORY:
            coverage = (
                ", ".join(sorted(set(table["district"].to_pylist())))
                + ". Check district and source_path."
            )
        elif source == hinganghat.PDF:
            coverage = (
                "Wardha district, listed general and by-election wards"
                if folder == "2015"
                else "Hinganghat, serials 44–46 absent"
            )
        elif source == ratnagiri.PDF:
            coverage = "Ratnagiri district, elected member notice"
        elif source.name.startswith("hingoli_") and folder != "2012":
            if stem.endswith("_seats"):
                coverage = "Hingoli district, divisions in the elected member return"
            elif folder == "2002":
                coverage = "Hingoli district, divisions 7–9 unreadable"
            else:
                coverage = "Hingoli district, missing division 5"
        elif source == thane_register.PUBLIC:
            coverage = "Thane district, member register, party and dates only"
        elif source == hingoli.NOTICE:
            coverage = "Hingoli district, missing division 18"
        elif source == hingoli.SEATS:
            coverage = "Hingoli district, constituencies in the elected member return"
        elif source == loha.PDF:
            coverage = "Nanded, Loha block, August 2022 notices for 32 councils"
        elif folder == "historical":
            coverage = (
                "Selected GP rounds from RTI documents and the reservation workbook"
            )
        elif folder == "linkage":
            coverage = "Selected election pairs"
        else:
            coverage = "Maharashtra SEC reports" if tier == "gp_head" else "Mumbai only"
        rows.append(
            dict(
                **metadata,
                year=folder if folder.isdigit() else "",
                coverage=coverage,
                n_rows=table.num_rows,
                path=path.relative_to(RELEASE).as_posix(),
                sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                source_table=source.relative_to(DATA.parent).as_posix(),
            )
        )
    rows.sort(key=lambda r: r["path"])
    columns = ["path", "n_rows", "coverage", "source_table"]
    with (RELEASE / "catalog.csv").open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    lines = [
        "# Election tables",
        "",
        "Annual results omit nine undated events retained "
        "in [the source](sarpanch_results.parquet)."
        " See [definitions](../README.md) before pooling.",
        "",
        "| Table | Rows | Coverage | Built from |",
        "|---|---:|---|---|",
    ]
    for row in rows:
        path, count, coverage, source = [row[key] for key in columns]
        lines.append(
            f"| [{path}]({path}) | {count:,} | {coverage} "
            f"| [{source}](../../{source}) |"
        )
    (RELEASE / "CATALOG.md").write_text("\n".join(lines) + "\n")


if __name__ == "__main__":
    build()
