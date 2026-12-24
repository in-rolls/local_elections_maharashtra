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
        gazette = [
            r for r in records(2017, tier + "_reservations") if r["district"] == "Thane"
        ]
        assert early == {r["constituency_number"] for r in gazette}
        assert by_date == late
        assert len(seats) == len(early) + len(late)
        assert [
            r["constituency_number"] for r in seats if r["term_before_election"]
        ] == ([38] if tier == "zp_member" else [])


def test_hingoli():
    zp = [r for r in records(2012, "zp_member_seats") if r["district"] == "Hingoli"]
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


@pytest.mark.parametrize(
    "year,total,missing,women",
    [(2002, 50, {7, 8, 9}, 17), (2007, 50, {5}, 18), (2017, 52, set(), 26)],
)
def test_divisions(year, total, missing, women):
    seats = [r for r in records(year, "zp_member_seats") if r["district"] == "Hingoli"]
    labels = [
        r for r in records(year, "zp_member_reservations") if r["district"] == "Hingoli"
    ]
    numbers = {r["constituency_number"] for r in seats}
    assert numbers == set(range(1, total + 1))
    assert numbers - {r["constituency_number"] for r in labels} == missing
    assert sum(r["reserved_woman"] for r in labels) == women
    for rows in (labels, seats):
        assert len(rows) == len(
            {(r["source_page"], r["source_table_row"]) for r in rows}
        )
    if year == 2002:
        assert {
            r["constituency_number"] for r in labels if r["review_note"] == "faint"
        } == {22, 23, 24}
    if year == 2007:
        assert seats[4]["constituency_name_mr"] == "पेडगाव"
        assert labels[4]["source_page"] == 15 and labels[4]["constituency_number"] == 6
    if year == 2017:
        assert [
            (r["constituency_number"], r["reserved_woman"])
            for r in labels
            if r["review_note"] == "name_number_conflict"
        ] == [(13, 0), (14, 1)]
        assert seats[12]["constituency_name_mr"] == "येहळेगाव तु."
        assert seats[13]["constituency_name_mr"] == "नांदापुर"
        assert labels[33]["review_note"] == "different_heading"


def test_loha_carry_forward_and_rounding():
    rows = list(loha.comparison())
    with (CHECKS / "loha_2022.csv").open() as f:
        assert list(csv.DictReader(f)) == [
            {k: "" if v is None else str(v) for k, v in r.items()} for r in rows
        ]
    assert [r["gram_panchayat"] for r in rows if r["sc_st_counts_match"] is None] == [
        "Mangarul"
    ]
    shared = [r for r in rows if r["august_page"]]
    assert len(shared) == 32
    assert all(r["june_seats"] == r["august_seats"] for r in shared)
    assert [
        (r["gram_panchayat"], r["june_sc"], r["august_sc"])
        for r in shared
        if not r["sc_st_counts_match"]
    ] == [("Kaudgaon", 1, 0)]
    assert Counter((r["august_seats"], r["august_women_reserved"]) for r in shared) == {
        (7, 4): 22,
        (9, 5): 6,
        (11, 6): 2,
        (13, 7): 2,
    }
    assert all(r["august_women_reserved"] == r["half_rounded_up"] for r in shared)


@pytest.mark.parametrize(
    "year,page_counts",
    [
        (2002, [13, 11, 14, 14, 12, 12, 12, 12]),
        (2007, [15, 26, 25, 23, 11]),
        (2017, [20, 40, 35, 9]),
    ],
)
def test_hingoli_block_returns(year, page_counts):
    rows = records(year, "block_member_seats")
    assert [(r["source_page"], r["source_table_row"]) for r in rows] == [
        (page, row)
        for page, count in enumerate(page_counts, 1)
        for row in range(1, count + 1)
    ]
    assert [
        r["constituency_number"] for r in rows if not r["constituency_name_mr"]
    ] == ([6, 38, 59, 62, 66, 74, 91] if year == 2002 else [])
    if year == 2017:
        assert rows[67]["constituency_name_mr"] == "जलालदाभा"
        assert rows[103]["block"] == "Basmath"
    if year in (2007, 2017):
        labels = records(year, "zp_member_reservations")
        counts = Counter(r["block"] for r in labels if r["district"] == "Hingoli")
        if year == 2007:
            counts["Hingoli"] += 1
        assert Counter(r["block"] for r in rows) == counts + counts


@pytest.mark.parametrize(
    "tier,counts,women",
    [
        ("zp_member", dict(SC=10, BCC=18, GEN=39), 34),
        ("block_member", dict(SC=19, BCC=37, GEN=78), 68),
    ],
)
def test_kolhapur(tier, counts, women):
    rows = [
        r for r in records(2017, tier + "_reservations") if r["district"] == "Kolhapur"
    ]
    assert Counter(r["reserved_caste_local"] for r in rows) == counts
    assert sum(r["reserved_woman"] for r in rows) == women
    assert len({(r["source_page"], r["source_table_row"]) for r in rows}) == len(rows)
    assert rows[0]["constituency_number"] == 1
    assert rows[-1]["constituency_number"] == sum(counts.values())
    assert rows[-1]["reserved_caste_local"] == (
        "SC" if tier == "block_member" else "GEN"
    )


def test_district_rounds_and_scan_break():
    for year, n in [(1997, 58), (2002, 57), (2007, 57), (2012, 57), (2017, 55)]:
        seats = [
            r for r in records(year, "zp_member_seats") if r["district"] == "Ratnagiri"
        ]
        assert [r["constituency_number"] for r in seats] == list(range(1, n + 1))
        missing = {
            r["constituency_number"] for r in seats if not r["constituency_name_mr"]
        }
        assert missing == {1997: {3, 41}, 2017: {43}}.get(year, set())
    for tier, n, women in [("zp", 60, 30), ("block", 120, 51)]:
        rows = [
            r
            for r in records(2017, tier + "_member_reservations")
            if r["district"] == "Buldhana"
        ]
        assert [r["constituency_number"] for r in rows] == [
            i for i in range(1, n + 1) if not 97 <= i <= 112
        ]
        assert sum(r["reserved_woman"] for r in rows) == women


def test_wardha():
    for year, n, women in [
        (2015, 60, 35),
        (2017, 88, 49),
        (2018, 21, 12),
        (2019, 424, 239),
    ]:
        rows = [
            r
            for r in records(year, "gp_ward_reservations")
            if r["district"] == "Wardha"
        ]
        assert (
            len({(r["source_page"], r["source_table_row"]) for r in rows})
            == len(rows)
            == n
        )
        assert sum(r["reserved_woman"] or 0 for r in rows) == women
        assert sum(r["reserved_woman"] is None for r in rows) == int(year == 2017)
        if year == 2015:
            assert sum(r["vacancy_explicit"] for r in rows) == 4
            assert sum(r["election_type"] == "by" for r in rows) == 8
        if year == 2019:
            assert {r["gp_number"] for r in rows} == set(range(1, 57)) - {44, 45, 46}
            assert [r["gp_number"] for r in rows if r["ward_number"] is None] == [
                32,
                32,
            ]


def test_roster_and_register_totals():
    from datetime import date

    with (MANUAL / "buldhana_gp_roster.csv").open() as f:
        roster = list(csv.DictReader(f))
    assert [int(r["serial"]) for r in roster] == list(range(1, 870))
    assert [r["serial"] for r in roster if not r["reservation_raw"]] == ["483", "641"]
    for r in roster:
        date(int(r["expiry_year"]), int(r["expiry_month"]), int(r["expiry_day"]))
    with (MANUAL / "rti_rosters/reservation_data.csv").open() as f:
        blocks = Counter(
            r["SubDistrictname"]
            for r in csv.DictReader(f)
            if r["Districtname"] == "Buldana"
        )
    assert blocks == Counter(r["block"] for r in roster) + Counter(Lonar=1)
    with (MANUAL / "dharur_serials.csv").open() as f:
        rows = list(csv.DictReader(f))
    assert [int(r["short_original_page"]) for r in rows] == list(range(2, 57))
    assert [
        int(r["long_original_page"]) for r in rows if r["long_original_page"]
    ] == list(range(110, 164))
    assert (
        sum(int(r["last_serial"]) for r in rows)
        == 45 + 45 + 4 + 7 + 63 + 66 + 108 + 173
    )
