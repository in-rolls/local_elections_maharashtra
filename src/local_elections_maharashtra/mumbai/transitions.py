"""Link successive Mumbai elections, preserving the basis of each comparison."""

import pandas as pd

from local_elections_maharashtra.mumbai.historical import name_tokens
from local_elections_maharashtra.paths import DATA

BASE = DATA / "maharashtra"
RELEASE = BASE / "release/mumbai"
OUTPUT = RELEASE / "ward_transitions.csv"


def ward_index(frame):
    frame["ward_no"] = pd.to_numeric(frame["ward_no"], errors="raise")
    if not frame["ward_no"].is_unique or set(frame["ward_no"]) != set(range(1, 228)):
        raise ValueError("Expected all 227 Mumbai ward numbers")
    return frame.set_index("ward_no").sort_index()


def panel(previous, year, geography, outcome, prior, current, female, prior_caste=None, current_caste=None):
    return pd.DataFrame(
        dict(
            prior_year=previous,
            year=year,
            geography=geography,
            outcome_source=outcome,
            prior_quota=prior,
            current_quota=current,
            female=female,
            prior_caste=prior_caste,
            current_caste=current_caste,
        )
    ).reset_index()


def build():
    original = ward_index(pd.read_parquet(RELEASE / "bhavnani_comparison_1997_2002.parquet"))
    seats = ward_index(pd.read_csv(RELEASE / "bmc_seats_2007.csv"))
    profiles = pd.read_csv(RELEASE / "praja_ward_ratings_2011_2018.csv")
    early = ward_index(profiles.loc[profiles.survey_year.eq(2011)].copy())
    later = ward_index(profiles.loc[profiles.survey_year.eq(2013)].copy())
    audited = pd.read_parquet(RELEASE / "winner_sex_source_audit_2012_2017.parquet")
    current = {y: ward_index(audited.loc[audited.year.astype(int).eq(y)].copy()) for y in (2012, 2017)}
    published = ward_index(pd.read_csv(RELEASE / "bmc_winners_2026.csv"))
    boundaries = ward_index(
        pd.read_csv(BASE / "raw/mumbai/boundary_review/comparison_2017_2026/ward_boundary_review.csv").rename(
            columns={"ward": "ward_no"}
        )
    )
    exact = boundaries.full_description_agrees.eq(True) & boundaries.counts_agree.eq(True)
    reviewed = pd.read_csv(BASE / "reference/winner_sex_review_2026.csv").set_index("ward_no")
    eligible = published.loc[exact & published.woman_reserved.eq(0)]
    if not reviewed.index.is_unique or set(eligible.index) != set(reviewed.index) or not eligible.winner.equals(reviewed.winner.reindex(eligible.index)):
        raise ValueError("Review the winners in geographically matched open wards")
    # The author's four matched groups include 55 wards reserved in 2002.
    groups = {"1_NN": (0, 0), "2_RN": (1, 0), "3_NR": (0, 1), "4_RR": (1, 1)}
    ot = original.loc[original.groups_raw.isin(groups)].copy()
    prior_1997 = ot.groups_raw.map({label: pair[0] for label, pair in groups.items()})
    expected = ot.groups_raw.map({label: pair[1] for label, pair in groups.items()})
    if not ot.reserved_woman.eq(expected).all() or not ot.is_eligible.eq(expected.eq(0)).all():
        raise ValueError("Bhavnani group labels conflict with the replication sample")
    sex = {"Male": 0, "Female": 1}
    profile = early.councillor_sex_raw.map(sex)
    same_person = seats.winner.map(name_tokens).eq(early.councillor.fillna("").map(name_tokens))
    same_number = "same ward number; boundaries unverified"
    panels = [
        panel(1997, 2002, "Bhavnani eligible wards", "replication data", prior_1997, ot.reserved_woman, ot.winner_woman),
        panel(
            2002,
            2007,
            same_number,
            "winner matched to 2011 profile",
            original.reserved_woman,
            seats.woman_reserved,
            profile.where(same_person),
        ),
        panel(
            2002, 2007, same_number, "2011 sitting councilor sensitivity", original.reserved_woman, seats.woman_reserved, profile
        ),
        panel(
            2007,
            2012,
            same_number,
            "2013 councilor profile",
            seats.woman_reserved,
            current[2012].reserved_woman,
            later.councillor_sex_raw.map(sex),
            current_caste=current[2012].reserved_caste,
        ),
        panel(
            2012,
            2017,
            same_number,
            "winner matched to 2018 profile",
            current[2012].reserved_woman,
            current[2017].reserved_woman,
            current[2017].winner_woman,
            current[2012].reserved_caste,
            current[2017].reserved_caste,
        ),
        panel(
            2017,
            2026,
            "boundary descriptions and population totals agree",
            "reviewed winner",
            current[2017].reserved_woman[exact],
            published.woman_reserved[exact],
            reviewed.winner_woman,
            current[2017].reserved_caste[exact],
            published.caste_reservation[exact],
        ),
    ]
    result = pd.concat(panels, ignore_index=True)
    fields = ["prior_quota", "current_quota", "female"]
    result[fields] = result[fields].astype("Int64")
    if not result[fields].isin([0, 1]).where(result[fields].notna(), True).all().all():
        raise ValueError("Unexpected quota or winner code")
    return result


if __name__ == "__main__":
    build().to_csv(OUTPUT, index=False)
