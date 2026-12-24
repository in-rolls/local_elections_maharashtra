"""Publish only the Hingoli division schedules and the return's seat column."""

import hashlib
from pathlib import Path
from sys import argv

import pymupdf

from local_elections_maharashtra.paths import RAW

# Last schedule page with signatures and cutoff, in thousandths of height.
NOTICES = {
    "45df57cdc7b387271022fd7a1eebd0e761d4ed8205adc516b7f9f5cf61ddb805": (2002, 17, 550),
    "abc149109c991f54690871c412a5598f3c2edf541b18ef5a24bde1b301f5ea13": (2007, 18, 450),
    "b4af4e9f581d3bcc50607346f23d0737f47fe3596531e7248103a930f81e6aae": (2017, 6, 663),
}
# Only the right column of each reviewed return, starting on original page 2.
# Left, top and bottom in thousandths. Coordinates vary with scanner skew.
RETURNS = {
    "030fc7ca858ece8dc0a33be0dd003b16ff9f920cb7cc4f445230a4c990ae665c": (
        2002,
        [(704, 166, 948), (702, 87, 963), (725, 94, 714)],
    ),
    "268d17b4bd8809d756650afb587804023eb16f6b72e9ae0195126cece26bf4e9": (
        2007,
        [(733, 375, 968), (790, 37, 870), (739, 0, 784)],
    ),
    "9d674ef50a4bbda813678969dbde272c8b6e841a3dc0bd506c32adfd756fb674": (
        2017,
        [(784, 357, 936), (774, 58, 765)],
    ),
}


def publish(path):
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    with pymupdf.open(path) as doc, pymupdf.open() as out:
        if digest in NOTICES:
            year, last, end = NOTICES[digest]
            bounds = [
                (0, 0, end if n == last else 1000) for n in range(1, len(doc) + 1)
            ]
            first = 0
            kind = "reservations_tables"
        else:
            year, bounds = RETURNS[digest]
            first = 1
            kind = "seats_redacted"
        for index, (left, top, bottom) in enumerate(bounds, first):
            p = doc[index]
            if year == 2002 and index == 15:
                p.set_rotation(270)
            w, h = p.rect.width, p.rect.height
            box = pymupdf.Rect(w * left / 1000, h * top / 1000, w, h * bottom / 1000)
            pix = p.get_pixmap(clip=box, dpi=210, colorspace=pymupdf.csGRAY)
            dest = out.new_page(width=box.width, height=box.height)
            dest.insert_image(dest.rect, pixmap=pix)
        target = RAW / f"rti/hingoli_{year}_{kind}.pdf"
        with target.open("xb") as f:
            f.write(out.tobytes(no_new_id=True, deflate=True))


if __name__ == "__main__":
    for arg in argv[1:]:
        publish(Path(arg))
