"""Acquire the Karekurve-Ramachandra & Lee (2025) Mumbai deposit from Dataverse.

The Brihanmumbai Municipal Corporation files already held in
``data/maharashtra/raw/mumbai/`` are result tables. They state which seat a woman
was elected to, not which seat was reserved for one, for every cycle but one -
and that one (the 2007 sheet) carries the *2012* reservation beside the 2007
winners. The seat reservation for the 2007 and 2017 councils is public only in
the replication deposit for

    Karekurve-Ramachandra, Varun and Alexander Lee (2025). "Can Gender Quotas
    Improve Public Service Provision? Evidence from Indian Local Government."
    Comparative Political Studies 58(5). Harvard Dataverse,
    doi:10.7910/DVN/IO9SLQ, version 1, CC0 1.0.

which the authors digitised from the Maharashtra State Election Commission's
result handbooks. It also carries the Praja Foundation's ward-level citizen
ratings of councillors for six survey waves, which is why the whole deposit is
mirrored rather than the two columns the parser needs. Seven files, about 1 MB.
"""

import argparse
import csv
import hashlib
from urllib.request import urlopen

from local_elections_maharashtra.paths import ROOT

OUT = ROOT / "data/maharashtra/raw/mumbai/dataverse_IO9SLQ"
MANIFEST = OUT / "manifest.csv"
EXPECTED_DOCUMENTS = 7


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    with MANIFEST.open() as stream:
        rows = list(csv.DictReader(stream))
    if len(rows) != EXPECTED_DOCUMENTS:
        raise ValueError("Incomplete deposit manifest")
    for row in rows:
        path = OUT / row["file"]
        print(row["url"], path.name)
        if args.dry_run:
            continue
        if path.exists():
            content = path.read_bytes()
        else:
            with urlopen(row["url"], timeout=120) as response:
                content = response.read()
        if hashlib.sha256(content).hexdigest() != row["sha256"]:
            raise ValueError(f"Source checksum mismatch: {path}")
        if not path.exists():
            path.write_bytes(content)


if __name__ == "__main__":
    main()
