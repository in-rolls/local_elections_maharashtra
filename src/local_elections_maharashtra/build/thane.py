"""Read reservation column 5 from the two Thane schedules in Gazette 62."""

import hashlib

import pdfplumber
import pyarrow as pa

from local_elections_maharashtra.paths import RAW, ROOT

GAZETTE = RAW / "rti/thane_2017_gazette_62_redacted.pdf"
SHA = "4da22e77a4d5033525fcf9129f0ee01d667c6023788c283c8404ad6a15e8c3d8"
# The legacy PDF font has broken character order and missing Unicode mappings.
# Match whole text-layer labels reviewed against the printed Marathi.
BLOCKS = {
    "शहापरू": "Shahapur",
    "मरु बाड": "Murbad",
    "क(cid:202)याण": "Kalyan",
    "िभवंडी": "Bhiwandi",
    "अंबरनाथ": "Ambernath",
}
CATEGORIES = {
    "सवर्साधारण": "GEN",
    "अनसुिूचतजमाती": "ST",
    "अनसूिुचतजमाती": "ST",
    "अनसुिूचतजाती": "SC",
    "अनसूिुचतजाती": "SC",
    "नागिरकांचामागासवगर्(cid:290)वगर्": "BCC",
    "नागिरकांचामागास(cid:290)वगर्": "BCC",
}
WOMEN = "(मिहला)"


def reservations():
    if hashlib.sha256(GAZETTE.read_bytes()).hexdigest() != SHA:
        raise ValueError("Review the changed Thane gazette before parsing")
    with pdfplumber.open(GAZETTE) as doc:
        for tier, pages, expected in [
            ("zp_member", range(1, 6), set(range(1, 54)) - {38}),
            ("block_member", range(6, 14), set(range(1, 107)) - {75, 76}),
        ]:
            rows = []
            block = None
            for number in pages:
                (table,) = doc.pages[number - 1].extract_tables()
                start = 3 if number == pages.start else 0
                for i, cells in enumerate(table[start:], start + 1):
                    _, label, seat, name, raw, _, _ = cells
                    if label:
                        block = BLOCKS[label]
                    if not block or not name or not seat.isdecimal():
                        raise ValueError(f"Incomplete Thane entry on page {number}")
                    text = "".join(raw.split())
                    rows.append(
                        dict(
                            year=2017,
                            district="Thane",
                            block=block,
                            constituency_number=int(seat),
                            constituency_text_raw=name,
                            reservation_text_raw=raw,
                            reserved_caste_local=CATEGORIES[text.removesuffix(WOMEN)],
                            reserved_woman=int(text.endswith(WOMEN)),
                            source_path=GAZETTE.relative_to(ROOT).as_posix(),
                            source_sha256=SHA,
                            source_page=number,
                            source_table_row=i,
                        )
                    )
            if [r["constituency_number"] for r in rows] != sorted(expected):
                raise ValueError(f"Unexpected seat sequence for {tier}")
            yield GAZETTE, "2017", tier + "_reservations", pa.Table.from_pylist(rows)
