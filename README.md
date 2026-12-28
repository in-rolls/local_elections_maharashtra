# Maharashtra Local Elections

Start with the [year-first catalog](data/release/CATALOG.md) or [catalog.csv](data/release/catalog.csv). The [guide](data/README.md#year-first-tables) explains the undated records and source tables.

[![Code license: MIT](https://img.shields.io/badge/code-MIT-blue.svg)](LICENSE)
[![Data: CC0 1.0](https://img.shields.io/badge/data-CC0%201.0-lightgrey.svg)](#license)

Maharashtra's gram panchayat head (sarpanch) elections from the State Election Commission's (SEC)
reports, October 2017 to September 2024: one row per sarpanch seat event with its reservation
and, where the SEC's counting report has it, its candidates, votes and winner. Every row points
to the committed file and row it was read from.

The [Loha schedule](data/README.md#loha-2022) lists 256 ward seats across 32
councils. [Kaudgaon](data/README.md#loha-carry-forward-check) loses one SC seat between notices.
The [Hingoli returns](data/README.md#hingoli-district-divisions) identify 202
district seats and [404 block seats](data/README.md#hingoli-block-seats) across four rounds. The [Thane register](data/README.md#thane-member-register)
accounts for all 159 seats, including three missing from the reservation gazette.
The [Gondia workbooks](data/README.md#gondia-council-categories) supply undated
category evidence. See the [source review](data/manual/rti_rosters/source_review.csv)
for coverage and outstanding scans.

The [Majalgaon ward tables](data/README.md#majalgaon-2017) record 674 member
entries in 2017 and 80 in 2018. Several members can share a ward. In 2017,
the council numbers restart in December, so include the schedule date in joins.

[Kolhapur](data/README.md#kolhapur-2017) contributes 67 district and 134
block constituencies to the 2017 reservation tables. Filter by district
before matching constituency numbers.

[Ratnagiri, Buldhana and Wardha](data/README.md#ratnagiri-buldhana-and-wardha)
add 284 district divisions, 164 district and block reservations and 593
ward entries. The [Buldhana roster and Dharur register](data/README.md#roster-and-register-checks)
provide separate checks on coverage.

The [Thane 2017 reservation tables](data/README.md#thane-2017) cover 52 Zilla
Parishad and 104 Panchayat Samiti constituencies. Each record points to a
page and row in the [gazette with names and addresses removed](data/raw/rti/thane_2017_gazette_62_redacted.pdf).
The [RTI inventory](data/manual/rti_rosters/source_inventory.csv) lists 78 distinct files.
Only the sources identified in the catalog or source guide support published tables.

This is a sister repository of [in-rolls/local_elections](https://github.com/in-rolls/local_elections).
Column names follow that repository's pooled schema.

## Mumbai municipal elections

[Municipal sources and release tables](data/maharashtra/) cover BMC wards from 1997 through 2026. The [source review](data/maharashtra/source_review.md) documents the inputs and the limits of comparisons across elections. Run `make mumbai` to rebuild the final tables and `make mumbai-check` to check them. The national repository imports these tables at a pinned revision. The rural sarpanch collection follows below.

## Status: read this first

<!-- status:start -->

| | |
|---|---:|
| Sarpanch seat events (`sarpanch_results`) | 20,785 |
| from the SEC Ward-Seat Details reports | 20,778 |
| found only in SEC counting reports | 7 |
| with counting rows attached | 17,035 |
| winner named | 12,991 |
| Counting rows (`sarpanch_candidates`) | 66,408 in 17,036 contests |
| Election programmes | 55 (407 seats in by-elections) |

| Year | Seats | With counting rows | No counting rows | Shared place name | Winner named |
|---|---|---|---|---|---|
| 2017 | 5,337 | 3,992 | 1,343 | 2 | 0 |
| 2018 | 2,174 | 1,177 | 997 | 0 | 1,168 |
| 2019 | 1,359 | 634 | 721 | 4 | 628 |
| 2020 | 48 | 32 | 16 | 0 | 32 |
| 2022 | 9,505 | 9,185 | 320 | 0 | 9,155 |
| 2023 | 2,352 | 2,014 | 338 | 0 | 2,007 |
| 2024 | 1 | 1 | 0 | 0 | 1 |
| no year in the programme name | 9 | 0 | 9 | 0 | 0 |

<!-- status:end -->

- **One counting contest has no seat link.** Five rows from a 2017 contest match
  two seats by programme and place name. The rows remain in `sarpanch_candidates`
  without assigning the contest to either seat.
- **Sarpanch seats only.** The SEC portal collection excludes ward-member seats.
- **2017 has no candidate names.** Every 2017 counting row prints `NOTA` in the name column; the
  names are released as missing and no 2017 winner is named. Votes and ranks are kept.
- **No sarpanch rows for January 2021 or 4 August 2022.** The SEC reports hold none for those
  programmes; the depositor notes that in those rounds the sarpanch was chosen by the elected
  members rather than by voters.
- **Seats without results.** Many seats in the SEC's seat reports have no counting rows in these
  files; they keep their reservation and electors (`result_in_source` is false).

Sources, every column, what was changed from the sources, known issues and the checks are in
[data/README.md](data/README.md).

## Council history and term dates

[Council history](data/checks/gp_history.parquet) has one row per workbook local
body ID. Start with [coverage](data/checks/sarpanch_coverage.parquet), which has
six rounds per ID, and join council history on `lbid` to keep one row per ID
and round. Council history links the [SEC expiry register](data/checks/gp_expiry.parquet)
and dated Local Government Directory records. The 2021 flag identifies leads
for checking council records. It cannot establish indirect selection.
See [sources, linkage rules and examples](data/sec_expiry.md#council-history).

### Checking the January 2021 council list

[Expected reports](data/checks/council_programs.csv) summarizes the
[download log](data/search_log/files_examined.csv) by election program.
The ten January programs account for 123,777 expected ward-seat rows.
Amravati has two exports of 20,993 rows each. We count one per program.
The last date outside January, August 4, 2022, adds 2,051 rows.
A council can have several seats. These totals cannot measure council coverage.

`counting_min` and `counting_max` describe separate vote-counting reports.
`possible_truncation` flags a legacy Excel counting file with 65,535 rows
plus its header. Aurangabad's HTML counting report has 86,836 rows.
Neither file supplies a sarpanch result for that program.

`make checks` rebuilds this inventory offline. With the private Ward Seat
Details folder, run the following in the repository root.

```sh
.venv/bin/python -m local_elections_maharashtra.collect.council_reports "/path/to/Ward Seat Details Report"
```

The importer recognizes archived files by SHA-256 even when renamed.
For regenerated files, use the original download name or the program
name plus `.xls`. Supply a fresh directory with `--output` for a repeat run.
Add `--include-august` to require the August program too.

Local output in `dist/council-reports/` includes `programs.csv` and, when
reports are available, `councils.csv`. Each council row groups one spelling
of district, block and council within a program. Only a unique match after
normalizing case and whitespace receives a workbook ID. Review ambiguous
names and repeated IDs before counting councils. The importer rejects conflicting
copies and exits unsuccessfully for missing reports or exports with only
a structural match. A matching archived file establishes that a council appears
in a ward report. It cannot identify how its sarpanch was selected.

## Candidate GP links across elections

The [candidate links](data/release/gp_link_candidates.parquet) list every exact district, block, and GP name appearing in ordinary sarpanch returns in both 2017 and 2022 or both 2018 and 2023. Each row identifies the endpoint returns and any observed intervening elections. The [field definitions and limitations](data/README.md#candidate-gp-links) explain how to trace each event to its SEC source.

## Sarpanch reservation rosters, 1995-2020

The [historical roster](data/release/historical/gp_head_reservations.parquet) combines
RTI documents with Priyadarshi Amar’s reservation workbook. Use the SEC seat table
for the reservation at election time. The [coverage table](data/checks/sarpanch_coverage.parquet)
links the workbook's local body IDs to observed roster rounds and direct elections.
See [definitions and limits](data/README.md#coverage-and-workbook-additions) before
using the snapshot as a reference population.

<!-- rosters:start -->

| | |
|---|---:|
| GP-rounds (`sarpanch_rti_reservations`) | 20,102 |
| Distinct GP names within blocks / talukas / districts | 5,605 / 91 / 18 |
| Rounds | 1995, 2000, 2005, 2010, 2015, 2020 |
| Workbook-only rows | 6,732 |
| Values checked against the scans | 12,942 |
| Typed values corrected from the documents | 279 |
| Values from the scan readings only (1995 and 2000 rounds, blank cells, GPs not typed) | 3,233 |
| Blind check of 150 document-backed cells | 150 agree, 0 disagree |

<!-- rosters:end -->

## Data

| File | Each row is |
|---|---|
| [data/release/sarpanch_results.parquet](data/release/sarpanch_results.parquet) | a sarpanch seat in one SEC election programme: its reservation, electors and, where counted, winner and votes |
| [data/release/sarpanch_candidates.parquet](data/release/sarpanch_candidates.parquet) | a row of the SEC counting report: a candidate, or the NOTA count, with votes and rank |
| [data/release/sarpanch_rti_reservations.parquet](data/release/sarpanch_rti_reservations.parquet) | a GP in one reservation round (1995-2020): the category its sarpanch seat was reserved for, from RTI replies |

```python
import pandas as pd

seats = pd.read_parquet("data/release/sarpanch_results.parquet")
rows = pd.read_parquet("data/release/sarpanch_candidates.parquet")
seats.groupby(["year", "reserved_caste"])["reserved_woman"].mean()
contest = rows[rows["contest_id"] == seats["contest_id"].dropna().iloc[0]]
```

## Reproducing

```
make sync     # uv environment
make data     # rebuild data/release/ and data/checks/ offline from data/raw/, data/extracted/, data/manual/
make check    # lint, tests, and data/MANIFEST.json hashes
```

`make admit` wrote `data/raw/` and `data/extracted/` from the original SEC downloads, which are
not in this repository; only the depositor can run it.

## Citation

See [CITATION.cff](CITATION.cff). Please record the commit you used.

## License

Code is [MIT licensed](LICENSE).

The tables in `data/` are compiled from reports of the Maharashtra State Election Commission (SEC)
and from the depositor's RTI replies. The depositor claims no rights in those underlying public
records. The depositor's own contributions in `data/` (the cleaning, joins, ledgers and checks, and
the transcription and correction of the RTI rosters) are dedicated to the public domain under
[CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/). This dedication does not license the
SEC's or any other source publication. Please cite the repository as `CITATION.cff` describes.

## Year-first export

[The catalog](data/release/catalog.csv) lists one table per election year, office
and record type. The `path` is relative to the export. The `source_table` is
relative to this repository. See this repository's source descriptions for coverage.

Run `make year-first OUT=/path/to/new-directory` with the national
`local_elections` package on the Python path. Use Python 3.12+ and the national
PyArrow pin (23.0.1). For a source checkout, set
`PYTHONPATH=/path/to/local_elections/src` before running Make.
The export runs offline and requires a new output directory.

### Review additional RTI material locally

With Poppler's `pdfinfo` installed, run the following from the repository root
with a fresh output directory. The original folder is private.

```sh
.venv/bin/python -m local_elections_maharashtra.build.rti_inventory "/path/to/maharashtra rti"
```

In ignored `dist/rti-inventory/`, `files.csv` groups copies by SHA-256 and
checks membership in the roster document manifest. A workbook can be absent
from that manifest even when some of its values are already in the release.

`pending.csv` keeps rows with a nonblank period outside the reviewed workbook
subset. Row 1 means the first data row after the header. The script compares
four location and four period fields across the Excel sheet and CSV, then
checks the reviewed subset by row number, ignoring outer whitespace.
These files share a source. Agreement cannot verify the original transcription.

`checks.csv` has one row per nonblank pending cell. It searches the published
RTI roster using district, block and either English or Marathi GP name, folding
case and whitespace. `roster_years_at_location` lists matching rounds.
`same_roster_round` uses the roster's period mapping, including 2020 for
2021-25. Blank indicates insufficient geography. Names can change or repeat.

For `sec_check`, compare the reservation category and women's marker with
one general election in the same district, block and English GP name. Require
a unique location in the full workbook and one event in the comparison window.
Use 2017–19 for 2015-20 and 2021–24 for 2021-25. Omit by-elections, undated
records and 2020, when the round is unclear. These windows are assumptions.
Join `seat_event_id` to `sarpanch_results.parquet` for SEC source provenance.
When both recent workbook periods parse, `other_period_agrees` tests the
same SEC event against the other period as a check on timing.

Agreement applies only to comparable cells. Neither a match nor a difference
settles what the original draw document printed. The roster preserves the
workbook value and the comparison flag. Keep the private review files out of Git.

The public input is a column projection of the private Reservation Data CSV.
To recreate it in a staging checkout without the projection or its log entry, run
`.venv/bin/python -m local_elections_maharashtra.collect.workbook "/path/to/Reservation Data.csv"`.
The script verifies the original export hash. Ordinary builds use the committed projection.
