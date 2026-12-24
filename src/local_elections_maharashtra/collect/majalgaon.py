"""Retain the 2017 and 2018 schedules and omit names, cover letter and signatures."""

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


# Scan boundaries in units of 1/210 of page width. The third column
# shifts within pages, so the mask includes a margin on both sides.
BOUNDS = (
    (51, 107),
    (55, 113),
    (51, 104),
    (51, 105),
    (49, 106),
    (54, 107),
    (47, 107),
    (49, 105),
    (50, 106),
    (47, 104),
    (49, 108),
    (59, 111),
    (56, 110),
    (54, 110),
    (60, 109),
    (62, 116),
    (48, 109),
    (55, 109),
    (49, 109),
    (47, 103),
    (42, 100),
    (51, 109),
)


def earlier(path):
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != ORIGINAL:
        raise ValueError("Wrong scan for reviewed page coordinates")
    with pymupdf.open(stream=data, filetype="pdf") as doc:
        doc.select(range(1, 23))
        for n, (page, (left, right)) in enumerate(zip(doc, BOUNDS, strict=True), 2):
            scale = page.rect.width / 210
            spans = {2: [(39, 298)], 13: [(0, 171), (177, 298)]}.get(n, [(0, 298)])
            for top, bottom in spans:
                page.add_redact_annot(
                    (left * scale, top * scale, right * scale, bottom * scale)
                )
            if n == 23:
                page.add_redact_annot(
                    (0, 207 * scale, page.rect.width, page.rect.height)
                )
            page.apply_redactions(images=2)
        doc.set_metadata({})
        doc.del_xml_metadata()
        result = doc.tobytes(garbage=4, deflate=True, no_new_id=True)
    with PUBLIC.with_name("majalgaon_2017_wards_redacted.pdf").open("xb") as out:
        out.write(result)


if __name__ == "__main__":
    earlier(Path(argv[1]))
    redact(Path(argv[1]))
