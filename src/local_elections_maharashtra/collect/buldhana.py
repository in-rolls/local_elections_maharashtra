"""Keep Buldhana notice headings and district constituency columns only."""

import hashlib
from pathlib import Path
from sys import argv

import pymupdf

from local_elections_maharashtra.paths import RAW

ORIGINAL = "a5fb1ca01aa407cddb4400cd832416ba2ed47209be1ae2c164753976a88c0b60"
PDF = RAW / "rti/buldhana_2017_reservations.pdf"
# Column 4 shifts across pages. On page 33 the second notice
# starts below the last four district divisions.
BOUNDS = [0.419, 0.427, 0.437, 0.393, 0.39, 0.42, 0.427, 0.377, 0.399, 0.407, 0.416]


def redact(path):
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != ORIGINAL:
        raise ValueError("Unexpected Buldhana scan")
    with pymupdf.open(stream=data, filetype="pdf") as doc, pymupdf.open() as output:
        doc.select(range(28, 39))
        for n, (page, edge) in enumerate(zip(doc, BOUNDS, strict=True), 29):
            pix = page.get_pixmap(dpi=180, colorspace=pymupdf.csGRAY)
            w, h = pix.width, pix.height
            top = 0.694 if n == 29 else 0.082
            if n == 33:
                pix.set_rect((int(edge * w), int(top * h), w, int(0.366 * h)), (255,))
                top, edge = 0.573, 0.41
            pix.set_rect((int(edge * w), int(top * h), w, h), (255,))
            target = output.new_page(width=page.rect.width, height=page.rect.height)
            target.insert_image(target.rect, pixmap=pix)
        result = output.tobytes(garbage=4, deflate=True, no_new_id=True)
    with PDF.open("xb") as out:
        out.write(result)


if __name__ == "__main__":
    redact(Path(argv[1]))
