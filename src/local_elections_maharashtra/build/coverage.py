"""Join observed sarpanch records to the workbook reference list by round."""

import hashlib
from collections import Counter, defaultdict

import pandas as pd
import pyarrow.parquet as pq

from local_elections_maharashtra.build.rosters import LOCAL, TERMS, read_typed
from local_elections_maharashtra.build.rti_inventory import (
    ROSTERS,
    compare_cells,
    key,
    read,
    remaining,
    result_index,
    workbook_key,
)
from local_elections_maharashtra.collect.workbook import SOURCE
from local_elections_maharashtra.paths import CHECKS, FETCH_LOG, RELEASE, ROOT
from local_elections_maharashtra.readers import LABEL, tidy


def expand(base):
    path = SOURCE.relative_to(ROOT).as_posix()
    digest = hashlib.sha256(SOURCE.read_bytes()).hexdigest()
    if [r["sha256"] for r in read(FETCH_LOG) if r["path"] == path] != [digest]:
        raise ValueError("Reservation workbook checksum differs from fetch log")
    rows = read(SOURCE)
    if any(int(r["original_row_number"]) != i for i, r in enumerate(rows, 1)):
        raise ValueError("Workbook order changed")
    pending = list(remaining(rows, read(ROSTERS / "workbook_rows.csv")))
    results = pq.read_table(
        RELEASE / "sarpanch_results.parquet",
        columns=[
            "district",
            "block",
            "gram_panchayat",
            "year",
            "election_type",
            "reserved_raw",
            "reserved_caste",
            "reserved_woman",
            "seat_event_id",
        ],
    ).to_pylist()
    existing = base.fillna({"gram_panchayat_devanagari": ""})[
        [
            "district",
            "block",
            "gram_panchayat",
            "gram_panchayat_devanagari",
            "roster_year",
        ]
    ].to_dict("records")
    additions, withheld = [], []
    for cell in compare_cells(pending, rows, existing, results):
        n = cell["original_row_number"]
        raw = cell["value_raw"]
        period = cell["workbook_column"]
        caste, woman = read_typed(raw)
        if not all(workbook_key(cell)) or not caste:
            withheld.append(
                dict(
                    original_row_number=n,
                    workbook_column=period,
                    value_raw=raw,
                    reason=(
                        "missing geography"
                        if not all(workbook_key(cell))
                        else "unparsed"
                    ),
                )
            )
            continue
        if cell["same_roster_round"]:
            raise ValueError(f"Overlapping roster at {n} {period}")
        additions.append(
            dict(
                state="Maharashtra",
                district=tidy(cell["Districtname"]),
                district_raw=cell["Districtname"],
                block=tidy(cell["SubDistrictname"]),
                block_raw=cell["SubDistrictname"],
                gram_panchayat=tidy(cell["LBName"]),
                gram_panchayat_raw=cell["LBName"],
                gram_panchayat_devanagari=tidy(cell["LBName_LL"]) or None,
                tier="gp_head",
                tier_local="sarpanch",
                roster_year=TERMS[period],
                workbook_column=period,
                roster_year_basis="workbook_column",
                round_scope="unknown",
                reserved_raw=raw,
                reserved_caste_local=LOCAL[caste],
                reserved_caste=caste,
                reserved_woman=woman,
                reserved_label=LABEL[caste, woman],
                reserved_caste_scheme="sc_st_obc",
                workbook_value_raw=raw,
                transcription_corrected=False,
                document_check="workbook_only",
                transcription="priyadarshi_workbook",
                script="latin",
                source_path=path,
                source_row_number=n,
                source_sha256=digest,
                original_row_number=n,
                provenance_level="workbook",
                sec_check=cell["sec_check"],
                sec_event_id=cell["seat_event_id"] or None,
            )
        )
    pd.DataFrame(withheld).to_csv(CHECKS / "roster_exclusions.csv", index=False)
    extra = pd.DataFrame(additions)
    out = pd.concat(
        [base, extra.astype({k: base[k].dtype for k in extra if k in base})],
        ignore_index=True,
    )
    return coverage(rows, out, results)


def coverage(rows, roster, results):
    indexed = result_index(results)
    frequencies = Counter(map(workbook_key, rows))
    names = defaultdict(set)
    ids = {}
    for n, r in enumerate(rows, 1):
        if r["LBID"]:
            ids[n] = r["LBID"]
            if r["LBName_LL"]:
                names[key(r["Districtname"], r["SubDistrictname"], r["LBName_LL"])].add(
                    n
                )
    if len(set(ids.values())) != len(ids):
        raise ValueError("Repeated local body ID")
    links = {}
    linked = {}
    for r in roster.itertuples():
        n = r.original_row_number
        if pd.isna(n):
            candidates = names[key(r.district, r.block, r.gram_panchayat_devanagari)]
            if len(candidates) != 1:
                continue
            n = next(iter(candidates))
        if n not in ids:
            continue
        if (n, r.roster_year) in linked:
            raise ValueError(f"Multiple records at workbook row {n} in {r.roster_year}")
        linked[n, r.roster_year] = r
        links[r.Index] = ids[n]
    records = []
    for n, lbid in ids.items():
        row = rows[n - 1]
        place = workbook_key(row)
        for year in (1995, 2000, *TERMS.values()):
            entry = linked.get((n, year))
            period = {2015: "2015-20", 2020: "2021-25"}.get(year)
            events = indexed.get((place, period), [])
            if not period:
                status = "outside_window"
            elif frequencies[place] != 1 or len(events) > 1:
                status = "ambiguous"
            elif not events:
                status = "no_match"
            else:
                status = "matched"
            event = events[0] if status == "matched" else {}
            records.append(
                dict(
                    lbid=lbid,
                    original_row_number=n,
                    district=row["Districtname"],
                    block=row["SubDistrictname"],
                    gram_panchayat=row["LBName"],
                    expiry_year=row["ExpiryYear"] or None,
                    roster_year=year,
                    roster_source=entry.provenance_level if entry else None,
                    roster_category_known=bool(
                        entry and pd.notna(entry.reserved_caste)
                    ),
                    sec_match=status,
                    seat_event_id=event.get("seat_event_id"),
                    election_year=event.get("year"),
                    selection_method="direct" if event else "unknown",
                    existence_evidence="observed" if entry or event else "unknown",
                )
            )
    frame = pd.DataFrame(records)
    frame["election_year"] = frame["election_year"].astype("Int64")
    frame.to_parquet(CHECKS / "sarpanch_coverage.parquet", index=False)
    return roster.assign(lbid=pd.Series(links, dtype="string"))
