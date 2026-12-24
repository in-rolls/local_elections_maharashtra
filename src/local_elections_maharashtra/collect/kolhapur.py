"""Keep the 2017 gazette headers and columns 5 and 6, omitting personal fields."""

import hashlib
from pathlib import Path
from sys import argv

import pymupdf

from local_elections_maharashtra.paths import RAW

SOURCES = {
    "zp_member": (
        "8795cec60b66c35a900c6adbcbef3fa058fddb1cf5fb6a9b99216771666e0f45",
        17,
        21,
    ),
    "block_member": (
        "f7abff988d98856c4c3dd3bf1aa39f98f203932c2cdb59945f5ebcf0ad163da8",
        21,
        29,
    ),
}


def redact(path, tier):
    digest, start, end = SOURCES[tier]
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != digest:
        raise ValueError("Unexpected original gazette")
    # The originals have rotated page coordinates. Mask displayed pixels
    # and create new pages so no original images or text survive underneath.
    with pymupdf.open(stream=data, filetype="pdf") as doc, pymupdf.open() as output:
        for n in range(start, end + 1):
            page = doc[n - 1]
            pix = page.get_pixmap(dpi=200, colorspace=pymupdf.csGRAY)
            w, h = pix.width, pix.height
            top = int(h * (0.31 if n == start else 0.102))
            pix.set_rect((0, top, int(0.644 * w), h), (255,))
            if n == end:
                pix.set_rect((0, int(0.91 * h), w, h), (255,))
            target = output.new_page(width=page.rect.width, height=page.rect.height)
            target.insert_image(target.rect, pixmap=pix)
        result = output.tobytes(garbage=4, deflate=True, no_new_id=True)
    with (RAW / f"rti/kolhapur_2017_{tier}.pdf").open("xb") as out:
        out.write(result)


if __name__ == "__main__":
    for tier, path in zip(SOURCES, argv[1:], strict=True):
        redact(Path(path), tier)
