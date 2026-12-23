"""Every folder of the repository, named once."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data"
RAW = DATA / "raw"
EXTRACTED = DATA / "extracted"
MANUAL = DATA / "manual"
RELEASE = DATA / "release"
CHECKS = DATA / "checks"
SEARCH_LOG = DATA / "search_log"
FETCH_LOG = RAW / "fetch_log.csv"
EXTRACTS = EXTRACTED / "sarpanch_extracts.csv"
MEMBER_ELECTORS = EXTRACTED / "member_gp_electors.csv"

# The shared log also records municipal sources, term schedules and workbook extracts.
SEC_REPORT_PATHS = ("data/raw/sec/counting/", "data/raw/sec/ward_seat/", "data/raw/sec/winner_report/")
