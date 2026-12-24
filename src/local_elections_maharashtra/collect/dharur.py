"""Preserve serials and the handwritten summary without the contact columns."""

import hashlib
from pathlib import Path
from sys import argv

import pymupdf

from local_elections_maharashtra.paths import RAW

SHORT = "f8c4deca5540e7fd12246f520a1ab299996bd960756e72492e9140b5a5610237"
LONG = "56995e6a411d4783a1b6cde767ee152f0490e635c575f99d2c0b42127aea7674"
PDF = RAW / "rti/dharur_serials.pdf"


def redact(short, long):
    with pymupdf.open() as out:
        # Page 113 of the second scan shows the rows obscured on short page 5.
        for path, sha, pages in [(short, SHORT, range(2, 58)), (long, LONG, [113])]:
            if hashlib.sha256(path.read_bytes()).hexdigest() != sha:
                raise ValueError("Unexpected Dharur file")
            with pymupdf.open(path) as doc:
                for n in pages:
                    page = doc[n - 1]
                    box = page.rect
                    if n == 57:
                        box.y1 *= 0.5
                        box.x1 *= 0.34
                    else:
                        box.y0 = box.height * 0.80
                    pix = page.get_pixmap(
                        matrix=pymupdf.Matrix(2, 2).prerotate(90),
                        clip=box,
                        colorspace=pymupdf.csGRAY,
                    )
                    target = out.new_page(width=pix.width / 2, height=pix.height / 2)
                    target.insert_image(target.rect, pixmap=pix)
        result = out.tobytes(garbage=4, deflate=True, no_new_id=True)
    with PDF.open("xb") as f:
        f.write(result)


if __name__ == "__main__":
    redact(Path(argv[1]), Path(argv[2]))
