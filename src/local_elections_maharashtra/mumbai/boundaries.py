import csv
import re
import subprocess

import pandas as pd
from rapidfuzz import fuzz

from local_elections_maharashtra.paths import DATA


def pdf_text(path):
    return subprocess.check_output(["pdftotext", "-raw", str(path), "-"]).decode()


def descriptions(text):
    normalized = re.sub(r"\s+", " ", text)
    head = re.compile(r"Ward\s*No[.\s:-]*(\d{1,3})\s*Populatio\s*n", re.I)
    hits = list(head.finditer(normalized))
    rows = {}
    for i, hit in enumerate(hits):
        end = hits[i + 1].start() if i + 1 < len(hits) else len(normalized)
        body = normalized[hit.end() : end]
        counts = re.search(
            r"Total\s*[-–:]?\s*([\d,]+)\s*S\.?\s*C\.?\s*[-–:]?\s*([\d,]+)\s*S\.?\s*T\.?\s*[-–:]?\s*([\d,]+)", body, re.I
        )
        path = re.search(r"\bA line starting\b.{20,12000}?\bthe starting point\b", body, re.I)
        ward = int(hit[1])
        if ward in rows:
            raise ValueError(ward)
        rows[ward] = (tuple(int(n.replace(",", "")) for n in counts.groups()) if counts else None, path[0] if path else "")
    return rows


def key(s):
    return re.sub(r"[^a-z0-9]", "", s.lower())


def main():
    base = DATA / "maharashtra/raw/mumbai"
    review = base / "boundary_review/comparison_2017_2026"
    earlier = {}
    for file in csv.DictReader((review / "sources.csv").open()):
        for ward, row in descriptions(
            pdf_text(
                base / "boundary_review" / ("boundary_a_ward_2017.pdf" if file["file"] == "A.pdf" else "2017/" + file["file"])
            )
        ).items():
            assert ward not in earlier
            earlier[ward] = row
    later = descriptions(pdf_text(base / "source_review/boundary_gazette_2025.pdf"))
    rows = []
    for w in range(1, 228):
        a, x = earlier.get(w, (None, ""))
        b, y = later.get(w, (None, ""))
        rows.append(
            dict(
                ward=w,
                pop_2017=a,
                pop_2025=b,
                counts_agree=(a == b) if a and b else None,
                full_description_agrees=key(x) == key(y) if x and y else None,
                similarity=round(fuzz.ratio(key(x), key(y)), 1) if x and y else None,
                description_2017=x,
                description_2025=y,
            )
        )
    d = pd.DataFrame(rows)
    d.to_csv(review / "ward_boundary_review.csv", index=False)
    print(d[["counts_agree", "full_description_agrees"]].value_counts(dropna=False))


if __name__ == "__main__":
    main()
