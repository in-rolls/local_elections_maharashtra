"""Check the 2021 screen against contradictory, repeated and missing identities."""

from datetime import date

import pandas as pd

from local_elections_maharashtra.build.history import history
from local_elections_maharashtra.paths import CHECKS, MANUAL


def test_candidate_requires_more_than_an_expiry_date():
    row = dict(
        LBID="12",
        Districtname="Ahmednagar",
        SubDistrictname="Akole",
        LBName="Badagi",
        ExpiryYear="2026",
        original_row_number="1",
    )
    record = dict(
        lbid="12",
        district="Ahilyanagar",
        block="AKOLE",
        panchayat="BADAGI",
        expiry_date=date(2026, 1, 31),
        source_row=4,
    )
    labels = [dict(name_raw="badagi", occurrences="7")]

    def first(rows, records, names=labels):
        return next(history(rows, records, [], [], names, {"12"}))

    exact = first([row], [record])
    assert exact["sec_expiry_match"] == "geography_alias"
    assert exact["candidate_2021"] and exact["direct_2021_24"]
    assert not first([row], [record], [])["candidate_2021"]
    assert not first([row], [record, record])["candidate_2021"]
    assert not first([row, row | {"LBID": "13"}], [record])["candidate_2021"]
    assert not first([row], [record | {"block": "Another"}])["candidate_2021"]
    assert not first([row], [record | {"expiry_date": date(2026, 3, 1)}])[
        "candidate_2021"
    ]
    assert first([row], [])["sec_expiry_match"] == "absent"


def test_sheet_and_id_joins():
    frame = pd.read_parquet(CHECKS / "gp_history.parquet")
    sec = pd.read_parquet(CHECKS / "gp_expiry.parquet")
    names = pd.read_csv(MANUAL / "names_2021.csv", keep_default_na=False)
    assert len(frame) == frame.lbid.nunique() == 27813
    assert len(sec) == 27832 and sec.lbid.nunique() == 27828
    assert names.occurrences.sum() == 105148
    assert set(frame.loc[frame.sec_expiry_match == "multiple", "lbid"]) == {
        "10722",
        "37452",
        "24023",
        "2401",
    }
    joined = frame[frame.sec_expiry_date.notna()].merge(
        sec,
        left_on=["lbid", "sec_source_row"],
        right_on=["lbid", "source_row"],
        validate="1:1",
    )
    assert len(joined) == frame.sec_expiry_date.count() == 27527
    assert joined.sec_expiry_date.eq(joined.expiry_date).all()
    assert (
        joined.gram_panchayat.str.casefold()
        .str.split()
        .eq(joined.panchayat.str.casefold().str.split())
        .all()
    )
    assert (
        frame.loc[
            frame.sec_expiry_match.isin(["absent", "multiple", "place_differs"]),
            "sec_expiry_date",
        ]
        .isna()
        .all()
    )
    candidates = frame[frame.candidate_2021]
    assert len(candidates) == 7792
    assert (
        candidates.unique_name_both.all()
        and candidates.name_occurrences_2021.gt(0).all()
    )
    assert candidates.sec_expiry_date.between(date(2026, 1, 1), date(2026, 2, 28)).all()
    assert set(candidates.loc[candidates.direct_2021_24, "lbid"]) == {
        "25818",
        "18006",
        "25008",
    }


def test_dated_links_use_the_2022_snapshot():
    frame = pd.read_parquet(CHECKS / "gp_history.parquet")
    panel = pd.read_csv(MANUAL / "gp_feb2022.csv", dtype=str)
    linked = frame.dropna(subset=["lgd_gp_code"]).merge(
        panel, on="lgd_gp_code", validate="1:1"
    )
    assert len(linked) == frame.lgd_gp_code.count() == 15691
    assert linked.lgd_snapshot_date.astype(str).eq(linked.snapshot_date).all()
    assert linked.lgd_snapshot_date.eq(date(2022, 2, 5)).all()
    exact = linked[linked.lgd_match == "exact"]
    for left, right in [
        ("district", "district_name"),
        ("block", "block_name"),
        ("gram_panchayat", "gp_name"),
    ]:
        assert (
            exact[left]
            .str.casefold()
            .str.split()
            .eq(exact[right].str.casefold().str.split())
            .all()
        )
    assert linked.lgd_first_event.count() == 2999
    assert linked.lgd_creation.count() == 168
    assert frame.loc[frame.lgd_gp_code.isna(), "lgd_first_event"].isna().all()
