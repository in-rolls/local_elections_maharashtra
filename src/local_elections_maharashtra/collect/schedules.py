"""Publish table images only, with no hidden layers, signatures or contact fields."""

import hashlib
from pathlib import Path
from sys import argv

import pymupdf

from local_elections_maharashtra.paths import RAW

# Lower bounds in thousandths of page height, following the last ward.
AUGUST = [
    793,
    520,
    805,
    524,
    803,
    511,
    782,
    542,
    806,
    530,
    784,
    525,
    784,
    535,
    693,
    542,
    713,
    525,
    711,
    537,
    769,
    585,
    736,
    544,
    710,
    551,
    712,
    527,
    785,
    617,
    709,
    552,
    713,
    554,
    713,
    552,
    700,
    550,
    808,
    621,
    710,
    551,
    724,
    552,
    736,
    542,
    697,
    541,
    700,
    540,
    743,
    553,
    695,
    539,
    690,
    541,
    705,
    529,
    709,
    540,
    696,
    527,
    739,
    575,
]
SCHEDULES = {
    "e23b93fac6ce1e69fb2692ee3f7da184cffaa2e09fe88def6c9621da41028a25": (
        "loha_2022_06",
        [699] * 33,
    ),
    "db201219232e81640356e32fe76328c4d5033ba409cd914be65f1135f182690e": (
        "loha_2022_08",
        AUGUST,
    ),
    "de30f408b45de15a8d2d02d0cd7a8ca8b807c94cec3b8ea2ba5d31453af9feda": (
        "hingoli_2012_reservations",
        [580] + [1000] * 16,
    ),
}


def publish(path):
    stem, bounds = SCHEDULES[hashlib.sha256(path.read_bytes()).hexdigest()]
    target = RAW / f"rti/{stem}_tables.pdf"
    with pymupdf.open(path) as doc, pymupdf.open() as out:
        for page, bottom in zip(doc, bounds, strict=True):
            box = page.rect
            box.y1 = box.height * bottom / 1000
            pix = page.get_pixmap(clip=box, dpi=185, colorspace=pymupdf.csGRAY)
            dest = out.new_page(width=box.width, height=box.height)
            dest.insert_image(dest.rect, stream=pix.tobytes("jpeg", jpg_quality=90))
        with target.open("xb") as f:
            f.write(out.tobytes(no_new_id=True))


def kaudgaon(june, draft):
    """Retain June ward rows below the council summary and the draft count table."""
    inputs = [
        (
            june,
            "e23b93fac6ce1e69fb2692ee3f7da184cffaa2e09fe88def6c9621da41028a25",
            2,
            0.38,
            0.8,
        ),
        (
            draft,
            "75fbf6b00868131b6a51419d4c3a89a8e4ebff5e4df9c965a134a931af7bde61",
            22,
            0.1,
            0.46,
        ),
    ]
    with pymupdf.open() as out:
        for path, digest, page, top, bottom in inputs:
            if hashlib.sha256(path.read_bytes()).hexdigest() != digest:
                raise ValueError(path)
            with pymupdf.open(path) as doc:
                p = doc[page - 1]
                w, h = p.rect.width, p.rect.height
                box = pymupdf.Rect(0.08 * w, top * h, 0.975 * w, bottom * h)
                pix = p.get_pixmap(clip=box, dpi=210, colorspace=pymupdf.csGRAY)
                dest = out.new_page(width=box.width, height=box.height)
                dest.insert_image(dest.rect, pixmap=pix)
        with (RAW / "rti/kaudgaon_2022_tables.pdf").open("xb") as f:
            f.write(out.tobytes(no_new_id=True, deflate=True))


if __name__ == "__main__":
    if argv[1:2] == ["--kaudgaon"]:
        kaudgaon(Path(argv[2]), Path(argv[3]))
    else:
        for name in argv[1:]:
            publish(Path(name))
