"""Keep the written ward list and test it against the adjacent count sheet."""

import csv
import hashlib
from collections import Counter

import pyarrow as pa

from local_elections_maharashtra.paths import FETCH_LOG, MANUAL, RAW, ROOT

PDF = RAW / "rti/loha_2022_08_tables.pdf"
JUNE = RAW / "rti/loha_2022_06_tables.pdf"
AUGUST_ROWS = MANUAL / "loha_2022_august.csv"
JUNE_ROWS = MANUAL / "loha_2022_june.csv"
COLUMNS = {"SC": "sc", "ST": "st", "BCC": "bcc", "GEN": "general"}


def read(path):
    with path.open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def check_counts(row, columns):
    counts = Counter()
    for code, field in columns.items():
        total = int(row[field])
        women = int(row[field + "_women"])
        if not 0 <= women <= total:
            raise ValueError(row)
        counts[code] = total - women
        counts[code + "_W"] = women
    if sum(counts.values()) != int(row["seats"]) or sum(
        n for key, n in counts.items() if key.endswith("_W")
    ) != int(row["women"]):
        raise ValueError(row)
    return counts


def reservations():
    hashes = {ROOT / r["path"]: r["sha256"] for r in read(FETCH_LOG)}
    for path in (PDF, JUNE, AUGUST_ROWS, JUNE_ROWS):
        if hashlib.sha256(path.read_bytes()).hexdigest() != hashes[path]:
            raise ValueError(f"Changed Loha input: {path}")
    june = {}
    for page, row in enumerate(read(JUNE_ROWS), 1):
        counts = check_counts(row, {k: v for k, v in COLUMNS.items() if k != "BCC"})
        if int(row["source_page"]) != page or row["gram_panchayat"] in june:
            raise ValueError(row)
        june[row["gram_panchayat"]] = sum(counts.values())
    result = []
    totals = Counter()
    wards = Counter()
    for row in read(AUGUST_ROWS):
        name = row["gram_panchayat"]
        page = int(row["source_page"])
        ward = int(row["ward_number"])
        labels = row["categories"].split("|")
        counts = check_counts(row, COLUMNS)
        wards[name] += 1
        if (
            ward != wards[name]
            or page != 2 * len(wards) - 1
            or int(row["count_page"]) != page + 1
            or len(labels) != sum(counts.values())
            or not set(labels).issubset(counts)
        ):
            raise ValueError(row)
        totals[name] += len(labels)
        for position, label in enumerate(labels, 1):
            result.append(
                dict(
                    year=2022,
                    district="Nanded",
                    block="Loha",
                    gram_panchayat=name,
                    ward_number=ward,
                    slot_in_ward=position,
                    reserved_caste_local=label.removesuffix("_W"),
                    reserved_woman=int(label.endswith("_W")),
                    numeric_agreement=Counter(labels) == counts,
                    schedule_date_raw="17/08/2022",
                    source_page=page,
                    source_table_row=ward,
                    count_page=page + 1,
                    source_path=PDF.relative_to(ROOT).as_posix(),
                    source_sha256=hashes[PDF],
                )
            )
    if june.pop("Mangarul") != 7 or len(june) != 32 or dict(totals) != june:
        raise ValueError("Check council coverage and totals against June")
    yield PDF, "2022", "gp_ward_reservations", pa.Table.from_pylist(result)


def comparison():
    """Compare the published August seats with June, retaining unmatched councils."""
    import pyarrow.parquet as pq

    from local_elections_maharashtra.paths import RELEASE

    august = {}
    for row in pq.read_table(RELEASE / "2022/gp_ward_reservations.parquet").to_pylist():
        if (row["district"], row["block"]) != ("Nanded", "Loha"):
            continue
        group = august.setdefault(row["gram_panchayat"], Counter())
        group["seats"] += 1
        group[row["reserved_caste_local"]] += 1
        group["women"] += row["reserved_woman"]
        group["page"] = row["source_page"]
    for r in read(JUNE_ROWS):
        name = r["gram_panchayat"]
        a = august.pop(name, None)
        expected = (a["seats"] + 1) // 2 if a else None
        yield dict(
            gram_panchayat=name,
            june_page=r["source_page"],
            august_page=a["page"] if a else None,
            june_seats=int(r["seats"]),
            august_seats=a["seats"] if a else None,
            june_sc=int(r["sc"]),
            august_sc=a["SC"] if a else None,
            june_st=int(r["st"]),
            august_st=a["ST"] if a else None,
            sc_st_counts_match=(
                (a["SC"] == int(r["sc"]) and a["ST"] == int(r["st"])) if a else None
            ),
            august_women_reserved=a["women"] if a else None,
            half_rounded_up=expected,
        )
    if august:
        raise ValueError(f"August councils absent from June: {list(august)}")


if __name__ == "__main__":
    from local_elections_maharashtra.paths import CHECKS

    rows = list(comparison())
    with (CHECKS / "loha_2022.csv").open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
