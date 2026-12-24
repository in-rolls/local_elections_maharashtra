"""Check separate evidence against each release, including known contradictions."""

import csv
from collections import Counter

import pyarrow.parquet as pq
import pytest

from local_elections_maharashtra.build import gondia, loha
from local_elections_maharashtra.paths import CHECKS, MANUAL, RELEASE


def records(year, name):
    return pq.read_table(RELEASE / str(year) / (name + ".parquet")).to_pylist()


def test_thane_dates_and_missing_reservations():
    for tier, late in [("zp_member", {38}), ("block_member", {75, 76})]:
        seats = records(2017, tier + "_officeholders")
        by_date = {
            r["constituency_number"]
            for r in seats
            if r["election_date_raw"] == "27/12/2017"
        }
        early = {
            r["constituency_number"]
            for r in seats
            if r["election_date_raw"] == "14/12/2017"
        }
        gazette = records(2017, tier + "_reservations")
        assert early == {r["constituency_number"] for r in gazette}
        assert by_date == late
        assert len(seats) == len(early) + len(late)
        assert [
            r["constituency_number"] for r in seats if r["term_before_election"]
        ] == ([38] if tier == "zp_member" else [])


def test_hingoli():
    zp = records(2012, "zp_member_seats")
    ps = records(2012, "block_member_seats")
    assert Counter(r["block"] for r in ps) == Counter(r["block"] for r in zp + zp)
    assert [r["constituency_number"] for r in zp if not r["constituency_name_mr"]] == [
        49
    ]
    labels = records(2012, "zp_member_reservations")
    assert {r["constituency_number"] for r in zp} - {
        r["constituency_number"] for r in labels
    } == {18}
    assert sum(r["reserved_woman"] for r in labels) == 24
    assert len({(r["source_page"], r["source_table_row"]) for r in labels}) == 49


def test_loha():
    rows = records(2022, "gp_ward_reservations")
    wards = {(r["gram_panchayat"], r["ward_number"]) for r in rows}
    assert len(wards) == 102
    assert (
        len({(r["source_page"], r["ward_number"], r["slot_in_ward"]) for r in rows})
        == 256
    )
    assert sum(r["reserved_woman"] for r in rows) == 144
    assert Counter(
        (r["gram_panchayat"], r["ward_number"])
        for r in rows
        if not r["numeric_agreement"]
    ) == {("Bamani", 2): 2, ("Bamani", 3): 2}
    councils = {
        r["gram_panchayat"]
        for r in records(2022, "gp_head_results")
        if r["district"] == "Nanded" and r["block"] == "Loha"
    }
    assert {r["gram_panchayat"] for r in rows} == councils - {"Mangarul"}
    bad = dict(loha.read(loha.AUGUST_ROWS)[0], general_women="3")
    with pytest.raises(ValueError):
        loha.check_counts(bad, loha.COLUMNS)


def test_gondia():
    assert gondia.decode("×¯Ö¯Ö¸ü™üÖê»ÖÖ") == "पिपरटोला"
    assert gondia.category("†®Öã. •Ö´ÖÖŸÖß") == ("ST", 0)
    assert gondia.category("®ÖÖ´ÖÖ¯ÖÏ ÃÖ¾ÖÔÃÖÖ¬ÖÖ¸üÞÖ") == ("", "")
    with (CHECKS / "gondia_categories.csv").open() as f:
        rows = list(csv.DictReader(f))
    assert Counter(r["name_status"] for r in rows) == {
        "exact": 665,
        "unmatched": 226,
        "unread": 13,
    }
    assert len({(r["sha256"], r["sheet"], r["row"]) for r in rows}) == 904
    assert len({(r["sha256"], r["LBID"]) for r in rows if r["LBID"]}) == 665
    assert sum(not r["category"] for r in rows) == 21
    assert all(bool(r["LBID"]) == (r["name_status"] == "exact") for r in rows)


def test_source_review():
    directory = MANUAL / "rti_rosters"
    with (directory / "source_inventory.csv").open() as f:
        expected = {
            r["sha256"] for r in csv.DictReader(f) if r["in_roster_manifest"] == "False"
        }
    with (directory / "source_review.csv").open() as f:
        assert Counter(r["sha256"] for r in csv.DictReader(f)) == Counter(expected)
