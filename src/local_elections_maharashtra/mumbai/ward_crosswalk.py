"""Match the official English ward boundary routes without using ward numbers."""

import csv
import re

import pandas as pd
from rapidfuzz import fuzz, process

from local_elections_maharashtra.mumbai.boundaries import key, pdf_text
from local_elections_maharashtra.mumbai.transitions import BASE, RELEASE, ward_index

MAPS = BASE / "raw/mumbai/boundary_review"
HEADER = re.compile(r"Ward\s*No[.\s:-]*(\d{1,3})\s*Populatio\s*n", re.I)


def routes(path):
    text = re.sub(r"\s+", " ", pdf_text(path))
    headings = list(HEADER.finditer(text))
    result = {}
    for i, heading in enumerate(headings):
        ward = int(heading[1])
        stop = headings[i + 1].start() if i + 1 < len(headings) else len(text)
        body = text[heading.end() : stop]
        start = re.search(r"(?:A\s*line\s+(?:starting|staring)|From\s+the\s+junction)", body, re.I)
        route = body[start.start() :] if start else ""
        end = re.search(r"(?:starting\s*points?\b|in\s*this\s*ward\b)", route, re.I)
        if not end:
            end = re.search(r"place of departure|North\s*[-–:]\s*Ward No", route, re.I)
        total = re.search(r"Total\s*[-–:]?\s*([\d,]+)", body, re.I)
        if ward in result or not end or not total:
            raise ValueError(f"Review boundary extraction: {path.name}, ward {ward}")
        result[ward] = (route[: end.end()], int(total[1].replace(",", "")))
    return result


def build():
    prior = {}
    with (MAPS / "comparison_2017_2026/sources.csv").open() as stream:
        for row in csv.DictReader(stream):
            filename = row["file"]
            path = MAPS / ("boundary_a_ward_2017.pdf" if filename == "A.pdf" else "2017/" + filename)
            booklet = routes(path)
            if booklet.keys() & prior.keys():
                raise ValueError(f"Repeated ward in {path}")
            prior.update(booklet)
    later = routes(BASE / "raw/mumbai/source_review/boundary_gazette_2025.pdf")
    if prior.keys() != later.keys() or set(prior) != set(range(1, 228)):
        raise ValueError("Expected 227 ward descriptions in both elections")
    candidates = {ward: key(route) for ward, (route, _) in prior.items()}
    old = ward_index(pd.read_csv(BASE / "release/ulb_ward_2017.csv"))
    new = ward_index(pd.read_csv(RELEASE / "bmc_winners_2026.csv"))
    rows = []
    for ward, (route, total) in sorted(later.items()):
        best, second = process.extract(key(route), candidates, scorer=fuzz.ratio, limit=2)
        _, similarity, predecessor = best
        rows.append(
            dict(
                ward_no=ward,
                prior_ward_no=predecessor,
                route_similarity=similarity,
                runner_up_ward=second[2],
                runner_up_similarity=second[1],
                population_2017=prior[predecessor][1],
                population_2025=total,
                description_2017=prior[predecessor][0],
                description_2025=route,
                prior_quota=old.at[predecessor, "woman_reserved"],
                current_quota=new.at[ward, "woman_reserved"],
                prior_caste=old.at[predecessor, "caste_reservation"],
                female_reviewed=new.at[ward, "winner_woman_reviewed"],
                female_sec=int(new.at[ward, "sec_gender_reported"] == "F"),
                current_caste=new.at[ward, "caste_reservation"],
            )
        )
    result = pd.DataFrame(rows)
    if not result.prior_ward_no.is_unique or (result.route_similarity <= result.runner_up_similarity).any():
        raise ValueError("Ambiguous predecessor: review the official descriptions")
    return result


if __name__ == "__main__":
    build().to_csv(RELEASE / "ward_crosswalk_2017_2026.csv", index=False)
