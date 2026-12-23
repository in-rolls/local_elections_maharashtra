"""Check private SEC ward reports and retain only council-level evidence locally."""

import argparse
import hashlib
from collections import Counter
from pathlib import Path

import pandas as pd

from local_elections_maharashtra.build.rti_inventory import key
from local_elections_maharashtra.paths import CHECKS, ROOT, SEARCH_LOG
from local_elections_maharashtra.readers import kind_of, read_table, sarpanch_mask

DATES = ("15-01-2021", "20-01-2021", "04-08-2022")
PLACE = ["District", "Taluka", "LocalBody Name"]
PROGRAM = "Election Program Name"


def inventory():
    log = pd.read_csv(SEARCH_LOG / "files_examined.csv", keep_default_na=False)
    log["election_programme"] = log.election_programme.str.strip()
    programmes = log.election_programme
    ward = log[(log.kind == "ward_seat") & programmes.str.endswith(DATES)]
    targets = []
    for name, group in ward.groupby("election_programme"):
        sizes = set(group.rows.astype(int))
        if len(sizes) != 1 or not group.sarpanch_rows.astype(int).eq(0).all():
            raise ValueError(f"Review inconsistent ward inventory for {name}")
        counting = log[(log.kind == "counting") & (programmes == name)]
        targets.append(
            dict(
                program=name,
                expected_rows=sizes.pop(),
                ward_files=len(group),
                counting_min=int(counting.rows.astype(int).min()),
                counting_max=int(counting.rows.astype(int).max()),
                possible_truncation=bool(
                    (
                        (counting.format == "xls_biff")
                        & counting.rows.astype(int).eq(65535)
                    ).any()
                ),
            )
        )
    if len(targets) != 11:
        raise ValueError("Review changes to the 11 archived election programs")
    return pd.DataFrame(targets), ward


def inspect_report(data, program, expected):
    table, fmt, n = read_table(data)
    if n != 1 or kind_of(table.columns) != "ward_seat":
        raise ValueError("Expected one Ward-Seat Details table")
    if fmt == "xls_biff" and len(table) >= 65535:
        raise ValueError("Possible truncation at the legacy Excel sheet limit")
    if len(table) != expected or set(table[PROGRAM].str.strip()) != {program}:
        raise ValueError(f"Unexpected program or row count for {program}")
    if sarpanch_mask(table)[1].any():
        raise ValueError("Unexpected sarpanch seat")
    if any(
        not all(key(*place))
        for place in table[PLACE].itertuples(index=False, name=None)
    ):
        raise ValueError("Incomplete location")
    return table


def reconcile(folder, targets, ward, registry):
    index = {}
    for row in registry.itertuples():
        place = key(row.district, row.block, row.gram_panchayat)
        index[place] = row if place not in index else None
    paths = [
        p
        for p in folder.rglob("*")
        if p.suffix.lower() in {".xls", ".xlsx"}
        and p.is_file()
        and not p.name.startswith(("~$", "."))
    ]
    hashes = dict(zip(ward.sha256, ward.election_programme, strict=True))
    originals = dict(zip(ward.original_filename, ward.election_programme, strict=True))
    programs = set(targets.program)
    sizes = set(ward.bytes.astype(int))
    available = {}
    for path in paths:
        if (
            path.stem not in programs
            and path.name not in originals
            and path.stat().st_size not in sizes
        ):
            continue
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        program = hashes.get(digest, originals.get(path.name, path.stem))
        if program in programs:
            available.setdefault(program, {})[digest] = path
    evidence = []
    status = []
    for row in targets.itertuples():
        variants = available.get(row.program, {})
        if not variants:
            status.append("missing")
            continue
        baseline = None
        for path in sorted(variants.values()):
            table = inspect_report(path.read_bytes(), row.program, row.expected_rows)
            # Compare all cells and multiplicities, even for exports in different order.
            values = (
                tuple(sorted(table.columns)),
                Counter(table.sort_index(axis=1).itertuples(index=False, name=None)),
            )
            if baseline is not None and values != baseline:
                raise ValueError(f"Conflicting exports for {row.program}")
            baseline = values
        status.append(
            "archived_hash" if any(d in hashes for d in variants) else "structure_only"
        )
        groups = table.groupby(PLACE).size()
        keys = Counter(key(*place) for place in groups.index)
        for place, count in groups.items():
            identity = key(*place)
            match = index.get(identity) if keys[identity] == 1 else None
            evidence.append(
                dict(
                    program=row.program,
                    district_raw=place[0],
                    block_raw=place[1],
                    council_raw=place[2],
                    source_rows=count,
                    sha256="|".join(sorted(variants)),
                    verification=status[-1],
                    lbid=match.lbid if match else None,
                    link=(
                        "unique"
                        if match
                        else "ambiguous" if identity in index else "absent"
                    ),
                    candidate_2021=(
                        match.candidate_2021
                        if match and row.program.endswith(DATES[:2])
                        else None
                    ),
                )
            )
    return targets.assign(status=status), pd.DataFrame(evidence)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("folder", type=Path, nargs="?")
    source.add_argument(
        "--inventory-only",
        action="store_true",
        help="Rebuild the public program list from the SEC download log",
    )
    parser.add_argument(
        "--include-august",
        action="store_true",
        help="Also require the August 4, 2022 report",
    )
    parser.add_argument("--output", type=Path, default=ROOT / "dist/council-reports")
    args = parser.parse_args()
    targets, ward = inventory()
    if args.inventory_only:
        targets.to_csv(CHECKS / "council_programs.csv", index=False)
        return
    if not args.folder.is_dir():
        parser.error("Supply the local Ward Seat Details Report folder")
    if not args.include_august:
        targets = targets[targets.program.str.endswith(DATES[:2])]
    registry = pd.read_parquet(CHECKS / "gp_history.parquet")
    summary, evidence = reconcile(args.folder, targets, ward, registry)
    args.output.mkdir(exist_ok=False, parents=True)
    summary.to_csv(args.output / "programs.csv", index=False)
    if len(evidence):
        evidence.to_csv(args.output / "councils.csv", index=False)
    print(summary.status.value_counts().to_string())
    if not summary.status.eq("archived_hash").all():
        raise SystemExit(
            "Incomplete archive. Inspect programs.csv before using any matches."
        )


if __name__ == "__main__":
    main()
