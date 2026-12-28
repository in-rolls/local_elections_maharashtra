# SEC Gram Panchayat expiry roster, retrieved 17 November 2026

This additional release preserves a public SEC report of council term expiry
dates. It contains 27,832 source records for 27,828 distinct LBIDs. It contains
no candidates or ward-member records. It is separate from the sarpanch contest
and RTI reservation tables; an expiry date is not an actual election date.

## Sources and retrieval

The [official SEC homepage](https://mahasec.maharashtra.gov.in/) links its GP
upcoming-election report to an IP-address URL whose TLS hostname does not
match. The application works with valid certificate verification at
[www.mahasecelec.in](https://www.mahasecelec.in/UpcomingElectionProgram/UpcomingElectionProgram.aspx?MenuID=1400).
On that form, select From Date `01/01/2010`, To Date `31/12/2035`, leave district,
taluka and local body at All, press Search, then Export to Excel. An automated
retrieval must carry the session cookies and refreshed ASP.NET hidden fields
from GET to Search and from Search to Export. No login was required.

The server supplied `Report_UpComingElectionProgram17-11-2026.xls`. The response
is HTML rather than an Excel binary workbook. Its 64,766,280 original bytes are
preserved at `raw/sec/expiry/report_2026-11-17.xls`; SHA-256 is
`9cba1ca3965048fb9a1a1e8d694e7e2eb9c56a8f6bb55e849a1882c70f21d548`.
The adjacent `.fetch.json` records the URL, filters, collection time and response
headers. All added source files and download metadata are indexed with hashes
in `raw/fetch_log.csv` and the data manifest.

Three supporting public documents are preserved in `raw/sec/programmes/`:
the 2018–22 district-level year chart, the December 2020 election programme,
and the June 2022 order for the July/August round. Their original URLs and
collection metadata are in the fetch log and adjacent JSON files. These are
programme orders/counts, not a complete named GP mandate-history panel.

## Output and columns

`checks/gp_expiry.parquet` has one row per source-table data row. Repeated LBIDs
are preserved. `python -m local_elections_maharashtra.build.expiry` rebuilds it
offline; `make data` includes this step, and `make check` runs parser tests and
verifies the manifest. The parser checks the original checksum, table identity,
header, consecutive serials, ten fields after the serial and Parquet round trip. Source rows include the three
header rows in their numbering. Subtract three to recover the printed serial.

| Fields | Meaning |
|---|---|
| `lbid` | SEC local-body identifier, kept as a string; not assumed to be an LGD code |
| `panchayat`, `panchayat_marathi`, `district`, `block` | Printed names with display whitespace collapsed |
| The five corresponding `*_raw` fields | Exact decoded source-cell text, before whitespace cleanup |
| `expiry_day_raw`, `expiry_month_raw`, `expiry_year_raw` | Printed term-expiry components, without correction |
| `due_month_raw`, `due_year_raw` | Printed election-due components; not polling dates |
| `expiry_date` | Calendar-date derivative, Arrow date32; missing for invalid components |
| `date_issue` | Reason if a reported date cannot be converted, otherwise missing |
| `source_row`, `source_path`, `source_sha256` | Source table row, committed source path and hash |

`checks/changes.csv` counts whitespace cleanup and typed date derivation.
`checks/sec_expiry_summary.json` gives row, ID, invalid-date and expiry-year
counts. All dates in this snapshot are calendar-valid; that does not validate
their substantive meaning.

## Limits

Expiry years range from 2018 to 2031, including 14,129 rows in 2026. Four LBIDs
have multiple records with different dates. The mixture of old and future
dates means this is not a uniformly current roster. Do not deduplicate to an
arbitrary date, treat an absent contest as indirect selection, or subtract five
years from every date and present the result as an observed election date.
Actual mandate starts, replacements, administrators, boundary changes and
election method require additional evidence.

## Council history

[gp_history.parquet](checks/gp_history.parquet) has one row per nonblank workbook
local body ID (27,813). Start with [coverage](checks/sarpanch_coverage.parquet)
on the left and council history on the right. In pandas,
`coverage.merge(history, on="lbid", how="left", validate="many_to_one")`
keeps all 166,878 rows, one per ID and round. Council history describes dated observations.
An LGD event in one year does not establish continuous existence across rounds.
The coverage table retains the evidence from reservation and election reports.

| Fields | Source and interpretation |
|---|---|
| `lbid`, `original_row_number`, `district`, `block`, `gram_panchayat`, `workbook_expiry_year` | [Priyadarshi Amar's workbook](manual/rti_rosters/reservation_data.csv), first data row numbered 1 |
| `sec_expiry_match`, `sec_source_row`, `sec_expiry_date` | Link the SEC report by LBID. Copy the date only for a unique record with matching geography. A single conflicting record retains its source row for inspection. |
| `lgd_match`, `lgd_gp_code`, `lgd_snapshot_date` | [Maharashtra councils](manual/gp_feb2022.csv) in the February 5, 2022 village mapping. LGD codes and SEC identifiers are separate systems. |
| `lgd_first_event`, `lgd_creation` | [LGD lifecycle](manual/gp_lifecycle.csv) linked by snapshot code. Earliest recorded change and earliest explicit creation event, respectively. Dates describe the code and may reflect reorganization. |
| `name_occurrences_2021`, `unique_name_both` | Frequency of the English label in the [workbook list](manual/names_2021.csv) and whether the label occurs once each in the workbook geography and SEC expiry register. Repetitions do not count elections. |
| `candidate_2021`, `direct_2021_24` | Screening rule below and an independent flag for a uniquely linked direct contest in the coverage table's 2020 round. False means no qualifying match. |

### Workbook dates

[Workbook terms](manual/rti_rosters/workbook_terms.csv) preserves the original
date components and annotations for 27,933 rows. The history table joins the
27,813 identified councils using workbook row, LBID and expiry year together.
`workbook_expiry_date` combines the three printed expiry fields. It stays
missing for 252 incomplete dates. `workbook_due_expiry_date` uses the separate
due fields and is complete. The strings `workbook_remark_raw`,
`workbook_remarks_raw` and `workbook_reference_raw` preserve the distinct
Remark, Remarks and Reference columns without applying proposed corrections.

Of 27,561 complete expiry dates, 21,810 match the SEC date, 5,465 differ
and 286 lack a linked SEC date. The two snapshots can refer to different terms.
For example, LBID 25276 has July 15, 2021 in the workbook and October 9, 2027
in the SEC register. Neither date establishes when an election took place.

### Linkage checks

The SEC check requires the same ID and English council name, ignoring case
and whitespace. District and block agree for 24,756 records (`matched`).
Another 2,771 match after standardizing district and taluka labels
(`geography_alias`). We retain 210 `place_differs`, 72 `absent` and four
`multiple` IDs without copying an expiry date.

LGD matches require a unique district, block and council name on both sides.
There are 14,027 `exact` links after case and whitespace cleanup and 1,664
`normalized` links using the project's name rules. Other rows are `unlinked`.
Normalization removes punctuation and spaces, applies [geographic aliases](manual/aliases.csv)
including district and taluka renames, and handles GP prefixes and Khurd/Budruk
abbreviations. We also allow Buldana/Buldhana, both spellings used by the
[district government](https://buldhana.nic.in/en/public-utility/buldana/).
All names stay as printed in the inputs. Restrict to exact links for sensitivity.
Of the linked codes, 2,999 have a dated LGD change and 168 have a creation date.
Absence of a change record establishes neither age nor boundary stability.

### Interpreting the 2021 list

Column U of the private workbook's `2021 Reservations` sheet is headed
`2021 OG list`. It has 105,148 nonblank entries and 11,153 distinct labels.
It has no geography keys and its rows do not align with the worksheet's
first column. The source of the repeated labels is unconfirmed.

The screen requires presence in that list, a unique name in both geographic
registers, an accepted SEC ID and place link, workbook expiry year 2026 and
SEC expiry in January or February 2026. These are correlated sources.
Neither the name list nor an expiry establishes the election date, officeholder
or method of selection. Do not estimate the statewide share of indirect elections
from this screen. It systematically excludes common names.

Of 7,792 candidates, three also match the December 18, 2022 direct-election
program. Inspect Gaiwadi (25818), Pohale Tarf Borgaon (18006) and Vithhalwadi
(25008) before treating them as a single mandate. Both flags are preserved.
Badagi (30089) illustrates a candidate with a February 2022 LGD link (167564)
and a January 31, 2026 reported expiry. Its selection method remains unknown.

### Reproduction

`make data` uses the deposited extracts offline. To recreate the extracts,
use the original workbook and the parent directory of the sibling repositories.

```sh
.venv/bin/python -m local_elections_maharashtra.collect.history "/path/to/Seat Reservations-GP Expiry Dates.xlsx" "/path/to/in-rolls"
```

The collector checks the workbook and village panel hashes and reads a pinned
[LGD release](https://github.com/in-rolls/lgd/blob/e1042d9261256ed8d217b8c12dc76b4a35d1b6ed/data/release/lgd_gp_lifecycle.parquet).
The [village panel builder](https://github.com/in-rolls/village_gp_panel/blob/13b5464910a76ba7ecd083081b0e3582de93ca44/scripts/build_lgd_panel.py)
uses archived government directories. We project Maharashtra (state 27)
to distinct code, snapshot, district, block and council labels for 2022.
