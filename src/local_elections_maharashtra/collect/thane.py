"""Remove names and addresses from Gazette 62 while retaining source columns 1–5."""

import hashlib
import io
from pathlib import Path
from sys import argv

import pdfplumber
import pymupdf

from local_elections_maharashtra.paths import RAW

ORIGINAL = "d4bdee963aa785ce027b3ae0e990f2ffed5d4d2a9f8c3b17c12530bf77b9c9ff"
PUBLIC = RAW / "rti/thane_2017_gazette_62_redacted.pdf"


def redact(path):
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != ORIGINAL:
        raise ValueError("Review page geometry for any other gazette")
    with (
        pdfplumber.open(path) as original,
        pymupdf.open(stream=data, filetype="pdf") as doc,
    ):
        for page, parsed in zip(doc, original.pages, strict=True):
            (table,) = parsed.find_tables()
            left = table.rows[-1].cells[5][0]
            _, top, _, bottom = table.bbox
            page.add_redact_annot(
                (left + 0.1, top - 1, page.rect.width, bottom + 1),
                fill=False,
                cross_out=False,
            )
            if not page.apply_redactions(graphics=0):
                raise ValueError("Failed to remove columns")
        doc.set_metadata({})
        result = doc.tobytes(garbage=4, deflate=True, no_new_id=True)
        with pdfplumber.open(io.BytesIO(result)) as public:
            for a, b in zip(original.pages, public.pages, strict=True):
                for x, y in zip(a.extract_table(), b.extract_table(), strict=True):
                    if x[:5] != y[:5] or any(y[5:]):
                        raise ValueError(f"Inspect page {a.page_number}, row {x[2]}")
    with PUBLIC.open("xb") as stream:
        stream.write(result)
    print(hashlib.sha256(result).hexdigest())


if __name__ == "__main__":
    redact(Path(argv[1]))
