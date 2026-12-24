"""Keep Ratnagiri notice headings and district constituency columns only."""

import hashlib
from pathlib import Path
from sys import argv

import pymupdf

from local_elections_maharashtra.paths import RAW

ORIGINAL = "cf36ebadb8b285f4287bcc4f420365e1024669375efdd2fa16a14540db570be1"
PDF = RAW / "rti/ratnagiri_zp_seats.pdf"
# Right edge of column 3 and vertical range of the table, in displayed
# page fractions. The first pages of each notice also establish the year.
BOUNDS = [
    (0.446, 0.68, 0.88),
    (0.361, 0, 0.963),
    (0.378, 0, 0.66),
    (0, 0.487, 0.487),
    (0.427, 0, 0.95),
    (0.394, 0, 0.978),
    (0.442, 0, 0.939),
    (0.405, 0, 0.957),
    (0.449, 0, 0.41),
    (0.495, 0.686, 0.86),
    (0.384, 0, 0.96),
    (0.402, 0, 0.955),
    (0.44, 0, 0.66),
    (0.368, 0.77, 0.882),
    (0.366, 0, 0.949),
    (0.31, 0, 0.604),
    (0, 0.82, 0.82),
    (0.334, 0, 0.964),
    (0.329, 0, 0.93),
    (0.308, 0, 0.496),
]


def redact(path):
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != ORIGINAL:
        raise ValueError("Unexpected Ratnagiri scan")
    with pymupdf.open(stream=data, filetype="pdf") as doc, pymupdf.open() as output:
        for n, (page, (edge, start, end)) in enumerate(
            zip(doc, BOUNDS, strict=True), 1
        ):
            pix = page.get_pixmap(dpi=180, colorspace=pymupdf.csGRAY)
            w, h = pix.width, pix.height
            pix.set_rect((int(edge * w), int(start * h), w, h), (255,))
            pix.set_rect((0, int(end * h), w, h), (255,))
            if n == 7:
                pix.set_rect((int(0.418 * w), 0, w, int(0.459 * h)), (255,))
            if n == 9:
                pix.set_rect((int(0.427 * w), 0, w, int(0.25 * h)), (255,))
            if n == 12:
                # Handwritten phone numbers interrupt the block column.
                pix.set_rect((0, int(0.298 * h), int(0.26 * w), int(0.359 * h)), (255,))
            target = output.new_page(width=page.rect.width, height=page.rect.height)
            target.insert_image(target.rect, pixmap=pix)
        result = output.tobytes(garbage=4, deflate=True, no_new_id=True)
    with PDF.open("xb") as out:
        out.write(result)


if __name__ == "__main__":
    redact(Path(argv[1]))
