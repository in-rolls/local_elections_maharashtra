"""Parse the preserved SEC expiry-report HTML exported with an .xls suffix."""

import hashlib
import json
from collections import Counter
from datetime import date

import pandas as pd
from lxml import html

from local_elections_maharashtra.paths import CHECKS, RAW, ROOT


def report_rows(source):
    # The SEC export omits the closing td after the printed serial. HTML recovery
    # keeps it separate from LBID and yields one empty wrapper before the headers.
    doc = html.parse(source, parser=html.HTMLParser(encoding="utf-8", no_network=True))
    tables = doc.xpath('//table[@id="ContentPlaceHolder1_GVReport"]')
    if len(tables) != 1:
        raise ValueError("Expected exactly one SEC report")
    rows = [
        [c.text_content() for c in r.xpath("./td|./th")]
        for r in tables[0].xpath(".//tr")
    ]
    if rows and not any(c.strip() for c in rows[0]):
        rows = rows[1:]
    for serial, row in enumerate(rows[3:], 1):
        if len(row) != 11 or row[0].strip() != str(serial):
            raise ValueError(f"Invalid serial or width at record {serial}")
        rows[serial + 2] = row[1:]
    return rows


MONTHS = {
    name: i
    for i, name in enumerate(
        "January February March April May June July "
        "August September October November December".split(),
        1,
    )
}
SOURCE_COLUMNS = [
    "lbid",
    "panchayat",
    "panchayat_marathi",
    "district",
    "block",
    "expiry_day_raw",
    "expiry_month_raw",
    "expiry_year_raw",
    "due_month_raw",
    "due_year_raw",
]


def parse_rows(rows):
    if len(rows) < 4 or [v.strip() for v in rows[0]] != ["GramPanchayat Data"]:
        raise ValueError("Expected the SEC GP expiry table")
    if [v.strip() for v in rows[1]] != [
        "Sr.No.",
        "LBID",
        "Local Body Name",
        "Local Body Name In Marathi",
        "District",
        "Taluka",
        "Expiry Date",
        "Election Due Before",
    ] or [v.strip() for v in rows[2]] != ["Date", "Month", "Year", "Month", "Year"]:
        raise ValueError("Unrecognized report header")
    records = []
    for source_row, raw_row in enumerate(rows[3:], 4):
        row = [" ".join(value.split()) for value in raw_row]
        if len(row) != 10 or not row[0].isdigit():
            raise ValueError(f"Unexpected data row {source_row}: {row}")
        record = dict(zip(SOURCE_COLUMNS, row, strict=True))
        for column, value in zip(SOURCE_COLUMNS[5:], raw_row[5:], strict=True):
            record[column] = value
        for column, value in zip(SOURCE_COLUMNS[:5], raw_row[:5], strict=True):
            record[column + "_raw"] = value
        try:
            expiry = date(
                int(record["expiry_year_raw"]),
                MONTHS[record["expiry_month_raw"].strip()],
                int(record["expiry_day_raw"]),
            )
            issue = None
        except (ValueError, KeyError):
            expiry = None
            issue = "invalid_reported_expiry_date"
        record.update(source_row=source_row, expiry_date=expiry, date_issue=issue)
        records.append(record)
    return records


def main():
    import pyarrow as pa
    import pyarrow.parquet as pq

    source = RAW / "sec/expiry/report_2026-11-17.xls"
    metadata_path = source.with_suffix(".xls.fetch.json")
    output = CHECKS / "gp_expiry.parquet"
    with source.open("rb") as stream:
        checksum = hashlib.file_digest(stream, "sha256").hexdigest()
    metadata = json.loads(metadata_path.read_text())
    if checksum != metadata["sha256"]:
        raise ValueError("Source differs from preserved download metadata")
    records = parse_rows(report_rows(str(source)))
    schema = pa.schema(
        [
            (column, pa.string())
            for column in SOURCE_COLUMNS + [c + "_raw" for c in SOURCE_COLUMNS[:5]]
        ]
        + [
            ("source_row", pa.int64()),
            ("expiry_date", pa.date32()),
            ("date_issue", pa.string()),
        ]
    )
    for record in records:
        record.update(
            source_path=source.relative_to(ROOT).as_posix(), source_sha256=checksum
        )
    schema = schema.append(pa.field("source_path", pa.string())).append(
        pa.field("source_sha256", pa.string())
    )
    table = pa.Table.from_pylist(records, schema=schema)
    output.parent.mkdir(parents=True, exist_ok=True)
    pq.write_table(table, output)
    if not table.equals(pq.read_table(output)):
        raise ValueError("Parquet round trip changed the records")
    ids = Counter(record["lbid"] for record in records)
    years = Counter(record["expiry_year_raw"].strip() for record in records)
    report = {
        "source": metadata,
        "records": len(records),
        "lbids": len(ids),
        "lbids_with_multiple_records": sum(n > 1 for n in ids.values()),
        "invalid_expiry_dates": sum(
            record["date_issue"] is not None for record in records
        ),
        "expiry_year_counts": dict(sorted(years.items())),
        "interpretation": (
            "Reported expiry dates; no actual election dates, mandate starts "
            "or direct/indirect labels inferred."
        ),
    }
    changes = pd.read_csv(CHECKS / "changes.csv", keep_default_na=False)
    changes = changes[~changes["rule_id"].str.startswith("SEC-EXPIRY-")]
    additions = []
    for column in SOURCE_COLUMNS[:5]:
        changed = sum(r[column] != r[column + "_raw"] for r in records)
        additions.append(
            dict(
                rule_id="SEC-EXPIRY-WS",
                table="gp_expiry",
                column=column,
                raw_value="see " + column + "_raw",
                released_value="collapse surrounding/internal whitespace",
                rows_affected=changed,
                reason="consistent printed name representation; raw cells retained",
                evidence=source.relative_to(ROOT).as_posix(),
                decided_by="parser",
                decided_on="2026-11-17",
            )
        )
    additions.append(
        dict(
            rule_id="SEC-EXPIRY-DATE",
            table="gp_expiry",
            column="expiry_date",
            raw_value="expiry_day_raw / expiry_month_raw / expiry_year_raw",
            released_value="calendar date or null with date_issue",
            rows_affected=len(records),
            reason="typed derivative; reported components retained",
            evidence=source.relative_to(ROOT).as_posix(),
            decided_by="parser",
            decided_on="2026-11-17",
        )
    )
    pd.concat([changes, pd.DataFrame(additions)], ignore_index=True).to_csv(
        CHECKS / "changes.csv", index=False
    )
    output = CHECKS / "sec_expiry_summary.json"
    output.write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps({k: v for k, v in report.items() if k != "source"}, indent=2))


if __name__ == "__main__":
    main()
