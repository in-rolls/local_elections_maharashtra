"""Reassemble each original using the public catalog, independently of the writer."""

import csv
import hashlib
from collections import defaultdict

import pyarrow as pa
import pyarrow.parquet as pq

from local_elections_maharashtra.paths import RELEASE, ROOT


def test_round_trip():
    groups = defaultdict(list)
    with (RELEASE / "catalog.csv").open() as stream:
        rows = list(csv.DictReader(stream))
    assert len(rows) == len({row["path"] for row in rows})
    assert {p.relative_to(RELEASE).as_posix() for p in RELEASE.glob("*/*.parquet")} == {
        row["path"] for row in rows
    }
    for row in rows:
        path = RELEASE / row["path"]
        assert hashlib.sha256(path.read_bytes()).hexdigest() == row["sha256"]
        part = pq.read_table(path)
        assert part.num_rows == int(row["n_rows"])
        if "year" in part.column_names:
            assert set(part["year"].cast(pa.string()).to_pylist()) == {
                row["year"] or None
            }
        for field in ("state", "body_type", "tier", "record_type"):
            assert part[field].unique().to_pylist() == [row[field]]
        source = ROOT / row["source_table"]
        if source.name == "source_inventory.csv":
            tier = row["tier"]
            assert tier in {"zp_member", "block_member", "gp_ward"}
            if tier == "gp_ward":
                expected = {
                    f"data/raw/rti/majalgaon_{row['year']}_wards_redacted.pdf",
                    "data/raw/rti/wardha_wards.pdf",
                }
            elif row["record_type"] == "seat":
                year = row["year"]
                assert row["path"] == f"{year}/zp_member_seats.parquet"
                expected = {
                    f"data/raw/rti/hingoli_{year}_seats_redacted.pdf",
                    "data/raw/rti/ratnagiri_zp_seats.pdf",
                }
            else:
                assert row["path"] == f"2017/{tier}_reservations.parquet"
                expected = {
                    "data/raw/rti/thane_2017_gazette_62_redacted.pdf",
                    f"data/raw/rti/kolhapur_2017_{tier}.pdf",
                }
                if tier == "zp_member":
                    expected.add("data/raw/rti/hingoli_2017_reservations_tables.pdf")
                expected.add("data/raw/rti/buldhana_2017_reservations.pdf")
            assert set(part["source_path"].to_pylist()) == expected
            for record in part.select(["source_path", "source_sha256"]).to_pylist():
                assert (
                    hashlib.sha256(
                        (ROOT / record["source_path"]).read_bytes()
                    ).hexdigest()
                    == record["source_sha256"]
                )
            continue
        if source.suffix == ".pdf":
            assert source.name in {
                "ratnagiri_zp_seats.pdf",
                "wardha_wards.pdf",
                "thane_2017_gazette_62_redacted.pdf",
                "majalgaon_2017_wards_redacted.pdf",
                "majalgaon_2018_wards_redacted.pdf",
                "loha_2022_08_tables.pdf",
                "hingoli_2002_seats_redacted.pdf",
                "hingoli_2002_blocks_redacted.pdf",
                "hingoli_2007_blocks_redacted.pdf",
                "hingoli_2017_blocks_redacted.pdf",
                "hingoli_2007_seats_redacted.pdf",
                "hingoli_2017_seats_redacted.pdf",
                "hingoli_2002_reservations_tables.pdf",
                "hingoli_2007_reservations_tables.pdf",
                "hingoli_2012_seats_redacted.pdf",
                "hingoli_2012_reservations_tables.pdf",
            }
            assert part["source_sha256"].unique().to_pylist() == [
                hashlib.sha256(source.read_bytes()).hexdigest()
            ]
            continue
        if source.suffix == ".csv":
            with source.open(newline="", encoding="utf-8-sig") as stream:
                columns = next(csv.reader(stream))
        else:
            columns = pq.read_schema(source).names
        assert part.column_names[: len(columns)] == columns
        groups[source].append(part.select(columns))
    assert set(RELEASE.glob("*.parquet")) == {
        p for p in groups if p.suffix == ".parquet"
    }
    assert len([p for p in groups if p.suffix == ".csv"]) == 9
    for source, parts in groups.items():
        actual = pa.concat_tables(parts)
        if source.name == "thane_2017_register.csv":
            actual = pa.concat_tables(
                sorted(parts, key=lambda t: t["original_table"][0].as_py())
            )
        if source.suffix == ".csv":
            with source.open(newline="", encoding="utf-8-sig") as stream:
                assert [list(row.values()) for row in actual.to_pylist()] == list(
                    csv.reader(stream)
                )[1:]
        else:
            expected = pq.read_table(source)
            if "year" in expected.column_names:
                assert expected["year"].null_count == (
                    9 if source.name == "sarpanch_results.parquet" else 0
                )
                expected = expected.filter(expected["year"].is_valid())
                order = [
                    ("year", "ascending"),
                    ("source_path", "ascending"),
                    ("source_row_number", "ascending"),
                ]
                actual, expected = actual.sort_by(order), expected.sort_by(order)
            assert actual.equals(expected), source
