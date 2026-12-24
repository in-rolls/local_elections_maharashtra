"""Publish year-first views of the election tables without recoding raw fields."""

import csv
import hashlib

import pyarrow as pa
import pyarrow.compute as pc
import pyarrow.parquet as pq

from local_elections_maharashtra.paths import DATA, RELEASE

MUMBAI = DATA / "maharashtra/release"
OFFICE = "municipal_corporation_ward"


def tables():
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
        rural = stem.startswith("gp_head_")
        prefix = "gp_head" if rural else OFFICE
        metadata = dict(
            state="Maharashtra",
            body_type="gram_panchayat" if rural else "municipal_corporation",
            tier="gp_head" if rural else "ulb_ward",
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
        rows.append(
            dict(
                **metadata,
                year=folder if folder.isdigit() else "",
                coverage=(
                    "Selected GP rounds from RTI documents and the reservation workbook"
                    if stem.endswith("reservations")
                    else (
                        "Selected election pairs"
                        if folder == "linkage"
                        else "Maharashtra SEC reports" if rural else "Mumbai only"
                    )
                ),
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
