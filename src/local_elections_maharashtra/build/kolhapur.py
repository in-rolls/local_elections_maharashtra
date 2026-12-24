"""Read Kolhapur by office and constituency number within the 2017 gazette."""

import csv
import hashlib

import pyarrow as pa

from local_elections_maharashtra.paths import FETCH_LOG, MANUAL, RAW, ROOT

PAGES = {
    "zp_member": (17, [11, 15, 14, 14, 13]),
    "block_member": (21, [12, 17, 15, 15, 15, 15, 14, 17, 14]),
}


def append_kolhapur(table, tier):
    pdf = RAW / f"rti/kolhapur_2017_{tier}.pdf"
    readings = MANUAL / "kolhapur_2017.csv"
    with FETCH_LOG.open(encoding="utf-8") as f:
        hashes = {ROOT / r["path"]: r["sha256"] for r in csv.DictReader(f)}
    for p in (pdf, readings):
        if hashlib.sha256(p.read_bytes()).hexdigest() != hashes[p]:
            raise ValueError(f"Changed Kolhapur input: {p}")
    with readings.open(encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    if {r["tier"] for r in rows} != set(PAGES):
        raise ValueError("Unexpected Kolhapur office")
    start, counts = PAGES[tier]
    positions = ((p, i) for p, n in enumerate(counts, start) for i in range(1, n + 1))
    members = (r for r in rows if r["tier"] == tier)
    result = []
    for number, (r, (page, row)) in enumerate(zip(members, positions, strict=True), 1):
        if (
            int(r["original_page"]),
            int(r["source_table_row"]),
            int(r["constituency_number"]),
        ) != (page, row, number):
            raise ValueError(r)
        if r["category"] not in {"GEN", "BCC", "SC"} or r["women"] not in {"0", "1"}:
            raise ValueError(r)
        result.append(
            dict(
                year=2017,
                district="Kolhapur",
                constituency_number=number,
                reserved_caste_local=r["category"],
                reserved_woman=int(r["women"]),
                source_path=pdf.relative_to(ROOT).as_posix(),
                source_sha256=hashes[pdf],
                source_page=page - start + 1,
                source_table_row=row,
            )
        )
    return pa.concat_tables(
        [table, pa.Table.from_pylist(result)], promote_options="default"
    )
