"""Reconcile the deposited edition without importing the producer's join code."""

import hashlib

import pandas as pd

from local_elections_maharashtra.paths import CHECKS, MANUAL, RELEASE


def test_all_additional_cells_accounted_for():
    path = MANUAL / "rti_rosters/reservation_data.csv"
    source = pd.read_csv(path, dtype=str, keep_default_na=False)
    old = pd.read_csv(path.with_name("workbook_rows.csv"), dtype=str)
    extra = source[~source.original_row_number.isin(old.original_row_number)]
    expected = {
        (int(r["original_row_number"]), period): r[period]
        for r in extra.to_dict("records")
        for period in ("2005-10", "2010-15", "2015-20", "2021-25")
        if r[period].strip()
    }
    roster = pd.read_parquet(RELEASE / "sarpanch_rti_reservations.parquet")
    assert not roster.duplicated(
        ["district", "block", "gram_panchayat", "roster_year"]
    ).any()
    added = roster[roster.provenance_level == "workbook"]
    assert len(roster) == 20102 and len(added) == 6732
    assert added.source_sha256.eq(hashlib.sha256(path.read_bytes()).hexdigest()).all()
    assert added.document_check.eq("workbook_only").all()
    dropped = pd.read_csv(CHECKS / "roster_exclusions.csv", keep_default_na=False)
    actual = {
        (r.original_row_number, r.workbook_column): r.reserved_raw
        for r in added.itertuples()
    }
    actual.update(
        {
            (r.original_row_number, r.workbook_column): r.value_raw
            for r in dropped.itertuples()
        }
    )
    assert len(actual) == len(added) + len(dropped) == 6800
    assert actual == expected


def test_compare_original_reservation_labels():
    roster = pd.read_parquet(RELEASE / "sarpanch_rti_reservations.parquet")
    sec = pd.read_parquet(RELEASE / "sarpanch_results.parquet")
    linked = roster[roster.sec_event_id.notna()].merge(
        sec,
        left_on="sec_event_id",
        right_on="seat_event_id",
        validate="1:1",
        suffixes=("_draw", "_seat"),
    )
    assert len(linked) == roster.sec_event_id.notna().sum() == 1768

    def labels(series):
        return (
            series.str.upper()
            .str.replace("GENERAL", "GEN")
            .str.replace("WOMEN", "W")
            .str.replace("[^A-Z]", "", regex=True)
        )

    agree = labels(linked.reserved_raw_draw) == labels(linked.reserved_raw_seat)
    assert agree.sum() == 1726
    assert agree.eq(linked.sec_check == "agree").all()
    assert (
        linked.loc[linked.seat_event_id == "97afce753118", "sec_check"].item()
        == "disagree"
    )


def test_reference_population():
    source = pd.read_csv(MANUAL / "rti_rosters/reservation_data.csv", dtype=str)
    frame = pd.read_parquet(CHECKS / "sarpanch_coverage.parquet")
    ids = set(source.LBID.dropna())
    assert len(ids) == 27813
    assert not frame.duplicated(["lbid", "roster_year"]).any()
    assert set(frame.roster_year) == {1995, 2000, 2005, 2010, 2015, 2020}
    for _, group in frame.groupby("roster_year"):
        assert set(group.lbid) == ids
    roster = pd.read_parquet(RELEASE / "sarpanch_rti_reservations.parquet")
    rows = frame[frame.roster_source.notna()].merge(
        roster.dropna(subset=["lbid"]), on=["lbid", "roster_year"], validate="1:1"
    )
    assert len(rows) == frame.roster_source.count() == roster.lbid.count() == 19805
    assert rows.provenance_level.eq(rows.roster_source).all()
    assert rows.roster_category_known.eq(rows.reserved_caste.notna()).all()
    assert (
        rows.loc[rows.sec_event_id.notna(), "sec_event_id"]
        .eq(rows.loc[rows.sec_event_id.notna(), "seat_event_id"])
        .all()
    )
    matched = frame.seat_event_id.notna()
    assert matched.eq(frame.sec_match == "matched").all()
    assert frame.loc[~matched, "selection_method"].eq("unknown").all()
    assert (
        frame.loc[~matched & frame.roster_source.isna(), "existence_evidence"]
        .eq("unknown")
        .all()
    )
    sec = pd.read_parquet(RELEASE / "sarpanch_results.parquet")
    links = frame[matched].merge(sec, on="seat_event_id", validate="1:1")
    assert len(links) == matched.sum() == 17925
    assert (links.year == links.election_year).all()
    assert links.election_type.eq("General Election").all()
    assert links.loc[links.roster_year == 2015, "year"].between(2017, 2019).all()
    assert links.loc[links.roster_year == 2020, "year"].between(2021, 2024).all()
    for field in ["district", "block", "gram_panchayat"]:
        assert (
            links[field + "_x"]
            .str.lower()
            .str.split()
            .eq(links[field + "_y"].str.lower().str.split())
            .all()
        )
