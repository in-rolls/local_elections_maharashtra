"""Remove the officeholder name and sex columns from the Buldhana roster."""

import hashlib
from pathlib import Path
from sys import argv

import pymupdf

from local_elections_maharashtra.paths import RAW

ORIGINAL = "8e3908cde4091ab28e3e419d34637e013b14e8ee37f9420be20555f52b8d9afd"
PDF = RAW / "rti/buldhana_gp_roster.pdf"
# Column 4 left border at y=530 and 2860 in a 2000-unit-wide scan.
EDGES = [
    (695, 654),
    (726, 707),
    (722, 694),
    (734, 682),
    (699, 677),
    (729, 716),
    (739, 661),
    (728, 711),
    (720, 701),
    (749, 718),
    (715, 646),
    (723, 723),
    (726, 706),
]


def redact(path):
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != ORIGINAL:
        raise ValueError("Wrong Buldhana roster")
    with pymupdf.open(stream=data, filetype="pdf") as doc, pymupdf.open() as out:
        for n, (top, bottom) in enumerate(EDGES, 1):
            page = doc[n]
            pix = page.get_pixmap(
                matrix=pymupdf.Matrix(2000 / page.rect.width, 2000 / page.rect.width),
                colorspace=pymupdf.csGRAY,
            )
            for y in range(374 if n == 1 else 0, pix.height):
                edge = round(top + (y - 530) * (bottom - top) / 2330)
                pix.set_rect((edge - 6, y, edge + 529, y + 1), (255,))
            target = out.new_page(width=page.rect.width, height=page.rect.height)
            target.insert_image(target.rect, pixmap=pix)
        result = out.tobytes(garbage=4, deflate=True, no_new_id=True)
    with PDF.open("xb") as f:
        f.write(result)


if __name__ == "__main__":
    redact(Path(argv[1]))
