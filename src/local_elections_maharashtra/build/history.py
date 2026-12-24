"""Trace Maharashtra council IDs across dated sources without inferring mandates."""

import hashlib
from collections import Counter
from datetime import date

import pandas as pd

from local_elections_maharashtra.build.rti_inventory import key, read, workbook_key
from local_elections_maharashtra.collect.rti_sources import TERMS
from local_elections_maharashtra.collect.workbook import SOURCE
from local_elections_maharashtra.paths import CHECKS, FETCH_LOG, MANUAL, ROOT
from local_elections_maharashtra.readers import aliases, gp_key, nk


def unique(rows, fields, normalizer=key):
    index = {}
    for row in rows:
        place = normalizer(*(row[field] for field in fields))
        if all(place):
            index[place] = None if place in index else row
    return index


def history(workbook, expiry, snapshot, lifecycle, labels, direct):
    districts, blocks = aliases()
    districts["buldana"] = "buldhana"

    def geography(district, block):
        return districts.get(nk(district), nk(district)), blocks.get(
            nk(block), nk(block)
        )

    def standardized(district, block, gp):
        return (*geography(district, block), gp_key(gp))

    by_id = unique(expiry, ["lbid"])
    by_place = unique(snapshot, ["district_name", "block_name", "gp_name"])
    normalized = unique(
        snapshot, ["district_name", "block_name", "gp_name"], standardized
    )
    frequencies = Counter(standardized(*workbook_key(r)) for r in workbook)
    events = unique(lifecycle, ["lgd_gp_code"])
    places = Counter(map(workbook_key, workbook))
    names = Counter(key(r["LBName"]) for r in workbook)
    sec_names = Counter(key(r["panchayat"]) for r in expiry)
    counts = Counter()
    for r in labels:
        counts[key(r["name_raw"])] += int(r["occurrences"])
    for row in workbook:
        lbid = row["LBID"]
        if not lbid:
            continue
        place = workbook_key(row)
        name = key(row["LBName"])
        sec = by_id.get((lbid,))
        if (lbid,) not in by_id:
            match = "absent"
        elif sec is None:
            match = "multiple"
        elif key(sec["district"], sec["block"], sec["panchayat"]) != place:
            if (
                geography(sec["district"], sec["block"]) == geography(*place[:2])
                and key(sec["panchayat"]) == name
            ):
                match = "geography_alias"
            else:
                match = "place_differs"
        else:
            match = "matched"
        end = sec["expiry_date"] if match in ("matched", "geography_alias") else None
        lgd = by_place.get(place) if places[place] == 1 else None
        method = "exact" if lgd else "unlinked"
        standard = standardized(*place)
        if not lgd and frequencies[standard] == 1 and normalized.get(standard):
            lgd = normalized[standard]
            method = "normalized"
        code = lgd["lgd_gp_code"] if lgd else None
        event = events.get((code,)) or {}
        distinct = names[name] == 1 and sec_names[name] == 1
        # Column U has no location key. Its row positions do not align with column A.
        candidate = bool(
            counts[name]
            and distinct
            and end
            and date(2026, 1, 1) <= end < date(2026, 3, 1)
            and row["ExpiryYear"] == "2026"
        )
        yield dict(
            lbid=lbid,
            original_row_number=int(row["original_row_number"]),
            district=row["Districtname"],
            block=row["SubDistrictname"],
            gram_panchayat=row["LBName"],
            workbook_expiry_year=row["ExpiryYear"] or None,
            sec_expiry_match=match,
            sec_source_row=sec["source_row"] if sec else None,
            sec_expiry_date=end,
            lgd_gp_code=code,
            lgd_match=method,
            lgd_snapshot_date=lgd["snapshot_date"] if lgd else None,
            lgd_first_event=event.get("first_event_date") or None,
            lgd_creation=event.get("created_date") or None,
            name_occurrences_2021=counts[name],
            unique_name_both=distinct,
            candidate_2021=candidate,
            direct_2021_24=lbid in direct,
        )


def add_terms(frame, terms):
    terms = pd.DataFrame(terms)
    terms = terms.loc[terms.LBID.ne("")].copy()
    terms["original_row_number"] = terms.original_row_number.astype(int)
    for prefix, name in (
        ("", "workbook_expiry_date"),
        ("Due", "workbook_due_expiry_date"),
    ):
        fields = terms[[prefix + "Expiry" + part for part in ("Date", "Month", "Year")]]
        complete = fields.ne("").all(axis=1)
        dates = fields.agg(" ".join, axis=1).where(complete)
        terms[name] = pd.to_datetime(dates, format="%d %B %Y").dt.date
    labels = {
        "LBID": "lbid",
        "ExpiryYear": "workbook_expiry_year",
        "Remark": "workbook_remark_raw",
        "Remarks": "workbook_remarks_raw",
        "Reference": "workbook_reference_raw",
    }
    keys = ["lbid", "original_row_number", "workbook_expiry_year"]
    keep = list(labels.values()) + [
        "original_row_number",
        "workbook_expiry_date",
        "workbook_due_expiry_date",
    ]
    joined = frame.merge(
        terms.rename(columns=labels)[keep],
        how="outer",
        on=keys,
        validate="1:1",
        indicator=True,
    )
    if not joined["_merge"].eq("both").all():
        raise ValueError("Workbook row, council ID or year differs")
    return joined.drop(columns="_merge").sort_values("original_row_number")


def main():
    logged = {row["path"]: row["sha256"] for row in read(FETCH_LOG)}
    inputs = [
        SOURCE,
        TERMS,
        MANUAL / "gp_feb2022.csv",
        MANUAL / "gp_lifecycle.csv",
        MANUAL / "names_2021.csv",
    ]
    for path in inputs:
        if (
            hashlib.sha256(path.read_bytes()).hexdigest()
            != logged[path.relative_to(ROOT).as_posix()]
        ):
            raise ValueError(f"Changed council input: {path}")
    workbook, terms, snapshot, life, names = map(read, inputs)
    expiry = pd.read_parquet(CHECKS / "gp_expiry.parquet").to_dict("records")
    coverage = pd.read_parquet(CHECKS / "sarpanch_coverage.parquet")
    direct = set(
        coverage.loc[
            (coverage.roster_year == 2020) & coverage.seat_event_id.notna(), "lbid"
        ]
    )
    frame = pd.DataFrame(history(workbook, expiry, snapshot, life, names, direct))
    if frame.lbid.duplicated().any() or frame.lgd_gp_code.dropna().duplicated().any():
        raise ValueError("Nonunique council link")
    if set(frame.lbid) != set(coverage.lbid):
        raise ValueError("Coverage and history populations differ")
    frame["sec_source_row"] = frame.sec_source_row.astype("Int64")
    for col in ["lgd_snapshot_date", "lgd_first_event", "lgd_creation"]:
        frame[col] = pd.to_datetime(frame[col]).dt.date
    frame = add_terms(frame, terms)
    frame.to_parquet(CHECKS / "gp_history.parquet", index=False)
    print(frame.sec_expiry_match.value_counts())
    print(frame[["lgd_gp_code", "lgd_first_event", "lgd_creation"]].count())
    print(pd.crosstab(frame.candidate_2021, frame.direct_2021_24))


if __name__ == "__main__":
    main()
