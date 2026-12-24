"""Keep Wardha notice headings, wards and reservations without member names."""

import hashlib
from pathlib import Path
from sys import argv

import pymupdf

from local_elections_maharashtra.paths import RAW

ORIGINAL = "4625caeb6f726d53a1a5bda69596408892f794b1d006a53de2fa3e28b6085cf5"
PDF = RAW / "rti/wardha_wards.pdf"
# Conservative mask around column 4 on each scan, in units of 1/700 width.
BOUNDS = [
    (279, 462),
    (245, 429),
    (255, 469),
    (232, 456),
    (312, 509),
    (246, 431),
    (245, 406),
    (248, 418),
    (270, 450),
    (245, 449),
    (244, 441),
    (259, 466),
    (235, 434),
    (228, 439),
    (241, 443),
    (271, 472),
    (244, 448),
    (245, 457),
    (230, 429),
    (244, 457),
    (223, 426),
    (266, 476),
    (236, 442),
    (232, 441),
    (271, 482),
    (236, 439),
    (266, 446),
]


def redact(path):
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != ORIGINAL:
        raise ValueError("Unexpected Hinganghat scan")
    with pymupdf.open(stream=data, filetype="pdf") as doc, pymupdf.open() as output:
        doc.select(range(1, 28))
        for n, (page, (left, right)) in enumerate(zip(doc, BOUNDS, strict=True), 2):
            pix = page.get_pixmap(dpi=180, colorspace=pymupdf.csGRAY)
            w, h = pix.width, pix.height
            top = {2: 0.342, 4: 0.354, 8: 0.35, 10: 0.419}.get(n, 0)
            spans = [(top, 1)]
            if n == 3:
                spans = [(0, 0.417), (0.45, 0.666), (0.716, 1)]
            for y1, y2 in spans:
                pix.set_rect(
                    (
                        int(left * w / 700),
                        int(y1 * h),
                        int(right * w / 700),
                        int(y2 * h),
                    ),
                    (255,),
                )
            if n in (7, 9):
                pix.set_rect((0, int((0.397 if n == 7 else 0.331) * h), w, h), (255,))
            if n == 28:
                pix.set_rect((0, int(0.411 * h), w, h), (255,))
            target = output.new_page(width=page.rect.width, height=page.rect.height)
            target.insert_image(target.rect, pixmap=pix)
        result = output.tobytes(garbage=4, deflate=True, no_new_id=True)
    with PDF.open("xb") as out:
        out.write(result)


if __name__ == "__main__":
    redact(Path(argv[1]))
