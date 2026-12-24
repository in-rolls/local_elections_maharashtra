"""Retain the February 2018 schedule and omit names, cover letter and signatures."""

import hashlib
from pathlib import Path
from sys import argv

import pymupdf

from local_elections_maharashtra.paths import RAW

ORIGINAL = "0ed400f9e23e315ec3b7aa14496b1dc30abf4d64d24cbe5f483d1dabb3528033"
PUBLIC = RAW / "rti/majalgaon_2018_wards_redacted.pdf"


def redact(path):
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != ORIGINAL:
        raise ValueError("Wrong scan for reviewed page coordinates")
    with pymupdf.open(stream=data, filetype="pdf") as doc:
        doc.select([22, 23, 24, 25])
        # The scan drifts horizontally. Keep only council, ward and category
        # columns and the date heading. Remove pixels, including underlying images.
        for page, (left, right) in zip(
            doc, [(146, 300), (154, 317), (155, 324), (166, 314)], strict=True
        ):
            if page.number == 0:
                page.add_redact_annot((0, 0, 595, 601))
            if page.number == 3:
                page.add_redact_annot((0, 316, 595, 842))
            top = 630 if page.number == 0 else 0
            page.add_redact_annot((left, top, right, 842))
            page.apply_redactions(images=2)
        doc.set_metadata({})
        doc.del_xml_metadata()
        result = doc.tobytes(garbage=4, deflate=True, no_new_id=True)
    with PUBLIC.open("xb") as out:
        out.write(result)
    print(hashlib.sha256(result).hexdigest())


if __name__ == "__main__":
    redact(Path(argv[1]))
