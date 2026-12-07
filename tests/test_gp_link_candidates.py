"""Evidence from the SEC returns for the published candidate-link screen."""

import pandas as pd

from local_elections_maharashtra.paths import RELEASE


def test_published_event_evidence():
    links = pd.read_parquet(RELEASE / "gp_link_candidates.parquet")
    seats = pd.read_parquet(RELEASE / "sarpanch_results.parquet").set_index(
        "seat_event_id"
    )
    assert seats.index.is_unique
    assert not links.duplicated(
        ["from_year", "to_year", "district", "block", "gram_panchayat"]
    ).any()
    for col in links.filter(regex="_ids$"):
        ids = links.loc[links[col].ne(""), col].str.split("|").explode()
        assert ids.isin(seats.index).all()
    assert (links.from_event_ids.ne("") & links.to_event_ids.ne("")).all()
    candidate = links[links.disposition.eq("candidate")]
    for side in ("from", "to"):
        ids = candidate[f"{side}_event_ids"]
        assert not ids.str.contains("|", regex=False).any()
        assert (
            seats.loc[ids, "year"].to_numpy() == candidate[f"{side}_year"]
        ).all()

    ropale = links.loc[
        links.district.eq("Solapur")
        & links.block.eq("Madha")
        & links.gram_panchayat.eq("Ropale Kh.")
        & links.from_year.eq(2017)
    ].squeeze()
    assert ropale.disposition == "intervening_event"
    assert (
        str(seats.loc[ropale.intervening_general_ids, "programme_date"])
        == "2018-09-26"
    )
