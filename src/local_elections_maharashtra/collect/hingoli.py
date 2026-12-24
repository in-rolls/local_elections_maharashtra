"""Make an image-only receipt of the Hingoli seat columns without personal data."""

import hashlib
from pathlib import Path
from sys import argv

import pymupdf

from local_elections_maharashtra.paths import RAW

ORIGINAL = "dd37a21060ffe82879d63830cd5fa6278d7eb9bcee5a32ff3b0c95ae05702d81"
PUBLIC = RAW / "rti/hingoli_2012_seats_redacted.pdf"

# In an 830-pixel-wide preview, the address column drifts with the scan.
# Keep the header above top and the two outer strips below it.
LIMITS = [
    (416, 276, 649, 649),
    (0, 267, 638, 633),
    (0, 218, 636, 617),
    (0, 246, 642, 622),
    (539, 235, 629, 662),
    (0, 176, 570, 605),
    (0, 204, 614, 571),
    (0, 230, 624, 651),
    (0, 234, 649, 625),
    (0, 176, 582, 609),
]


def redact(path):
    if hashlib.sha256(path.read_bytes()).hexdigest() != ORIGINAL:
        raise ValueError("Wrong Hingoli scan")
    with pymupdf.open(path) as doc, pymupdf.open() as out:
        for index, (top, left, start, end) in enumerate(LIMITS, 2):
            page = doc[index]
            pix = page.get_pixmap(dpi=200, colorspace=pymupdf.csGRAY)
            scale = pix.width / 830
            for y in range(int(top * scale), pix.height):
                right = start + (end - start) * y / pix.height
                pix.set_rect((int(left * scale), y, int(right * scale), y + 1), (255,))
            target = out.new_page(width=page.rect.width, height=page.rect.height)
            target.insert_image(target.rect, pixmap=pix)
        with PUBLIC.open("xb") as f:
            f.write(out.tobytes(deflate=True, no_new_id=True))


if __name__ == "__main__":
    redact(Path(argv[1]))
