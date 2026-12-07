"""Screen candidate GP links against intervening sarpanch returns."""

from collections import defaultdict
from datetime import date
from unicodedata import normalize

import pandas as pd

from local_elections_maharashtra.paths import RELEASE

PLACE = ["district", "block", "gram_panchayat"]
PERIODS = [(2017, 2022), (2018, 2023)]


def place_key(place):
    return tuple(
        " ".join(normalize("NFC", label).casefold().split()) for label in place
    )


def date_limits(event):
    if pd.notna(event.programme_date):
        day = pd.Timestamp(event.programme_date).date()
        return day, day
    if pd.notna(event.year):
        return date(int(event.year), 1, 1), date(int(event.year), 12, 31)
    return date.min, date.max


def event_ids(events):
    return "|".join(sorted(e.seat_event_id for e in events))


def screen(prior, later, history):
    evidence = {
        "intervening_general_ids": "",
        "intervening_by_election_ids": "",
        "uncertain_order_ids": "",
    }
    if (
        len(prior) != 1
        or len(later) != 1
        or any(
            pd.isna(e.shared_place_name) or e.shared_place_name
            for e in prior + later
        )
    ):
        return "ambiguous_endpoint", evidence
    first, last = prior[0], later[0]
    if any(
        pd.notna(e.reserved_source_conflict) and e.reserved_source_conflict
        for e in (first, last)
    ):
        return "conflicting_quota", evidence
    early_start, late_start = date_limits(first)
    early_end, late_end = date_limits(last)
    observed, uncertain = [], []
    for event in history:
        if event.seat_event_id in (first.seat_event_id, last.seat_event_id):
            continue
        early, late = date_limits(event)
        if late_start < early and late < early_end:
            observed.append(event)
        elif late >= early_start and early <= late_end:
            uncertain.append(event)
    evidence["intervening_general_ids"] = event_ids(
        [e for e in observed if e.election_type == "General Election"]
    )
    evidence["intervening_by_election_ids"] = event_ids(
        [e for e in observed if e.election_type == "By Election"]
    )
    evidence["uncertain_order_ids"] = event_ids(uncertain)
    if observed:
        return "intervening_event", evidence
    if uncertain:
        return "unresolved_event_order", evidence
    return "candidate", evidence


def audit(seats):
    if (
        seats.seat_event_id.isna().any()
        or seats.seat_event_id.duplicated().any()
    ):
        raise ValueError("Seat event IDs must be present and unique")
    if not seats.election_type.isin(["General Election", "By Election"]).all():
        raise ValueError("Unknown election type")
    history = defaultdict(list)
    ordinary = defaultdict(set)
    for event in seats.dropna(subset=PLACE).itertuples(index=False):
        place = tuple(getattr(event, key) for key in PLACE)
        history[place_key(place)].append(event)
        if event.election_type == "General Election" and pd.notna(event.year):
            ordinary[int(event.year)].add(place)

    rows = []
    for a, b in PERIODS:
        for place in sorted(ordinary[a] & ordinary[b]):
            events = history[place_key(place)]
            endpoints = defaultdict(list)
            for e in events:
                if e.election_type == "General Election" and pd.notna(e.year):
                    endpoints[int(e.year)].append(e)
            prior, later = endpoints[a], endpoints[b]
            disposition, evidence = screen(prior, later, events)
            rows.append(
                {
                    **dict(zip(PLACE, place, strict=True)),
                    "from_year": a,
                    "to_year": b,
                    "from_event_ids": event_ids(prior),
                    "to_event_ids": event_ids(later),
                    "disposition": disposition,
                    **evidence,
                }
            )
    return pd.DataFrame(rows)


def main():
    seats = pd.read_parquet(RELEASE / "sarpanch_results.parquet")
    result = audit(seats)
    result.to_parquet(RELEASE / "gp_link_candidates.parquet", index=False)
    print(result.groupby(["from_year", "to_year", "disposition"]).size())


if __name__ == "__main__":
    main()
