"""Keep the serial, block and constituency columns of three Hingoli returns."""

import hashlib
from pathlib import Path
from sys import argv

import pymupdf

from local_elections_maharashtra.collect.hingoli_divisions import RETURNS
from local_elections_maharashtra.paths import RAW

# Top, bottom and the two sloping boundaries of the private columns
# in thousandths of the page. The earlier handwritten pages drift most.
BOUNDS = {
    2002: (
        6,
        [
            (182, 980, 245, 220, 739, 704),
            (64, 975, 202, 208, 798, 799),
            (40, 970, 275, 270, 747, 736),
            (88, 966, 254, 226, 754, 690),
            (44, 962, 277, 229, 806, 763),
            (54, 953, 265, 242, 787, 766),
            (54, 959, 284, 251, 756, 722),
            (47, 847, 286, 282, 792, 798),
        ],
    ),
    2007: (
        5,
        [
            (382, 936, 230, 212, 762, 770),
            (0, 903, 244, 203, 754, 734),
            (45, 966, 249, 221, 774, 788),
            (26, 906, 281, 253, 798, 788),
            (27, 518, 256, 241, 791, 790),
        ],
    ),
    2017: (
        4,
        [
            (438, 919, 193, 209, 778, 797),
            (57, 931, 181, 183, 769, 773),
            (57, 928, 204, 207, 790, 790),
            (59, 262, 188, 188, 771, 771),
        ],
    ),
}


def publish(path):
    year, _ = RETURNS[hashlib.sha256(path.read_bytes()).hexdigest()]
    first, boxes = BOUNDS[year]
    with pymupdf.open(path) as doc, pymupdf.open() as out:
        for n, (top, bottom, left0, left1, right0, right1) in enumerate(boxes, first):
            page = doc[n - 1]
            h = page.rect.height
            rect = pymupdf.Rect(0, h * top / 1000, page.rect.width, h * bottom / 1000)
            pix = page.get_pixmap(clip=rect, dpi=210, colorspace=pymupdf.csGRAY)
            for y in range(pix.height):
                t = y / pix.height
                left = int((left0 + (left1 - left0) * t) * pix.width / 1000)
                right = int((right0 + (right1 - right0) * t) * pix.width / 1000)
                pix.set_rect((left, pix.y + y, right, pix.y + y + 1), (255,))
            dest = out.new_page(width=rect.width, height=rect.height)
            dest.insert_image(dest.rect, pixmap=pix)
        with (RAW / f"rti/hingoli_{year}_blocks_redacted.pdf").open("xb") as f:
            f.write(out.tobytes(deflate=True, no_new_id=True))


if __name__ == "__main__":
    for arg in argv[1:]:
        publish(Path(arg))
