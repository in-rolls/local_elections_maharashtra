# Data

## Sources

The rows of `sarpanch_results` and `sarpanch_candidates` come from reports of the Maharashtra
State Election Commission (SEC) election portal. The first downloads were made by hand in 2023 and 2024. File
names carry a date stamped by the portal; the URL and the time of each download were not
recorded, so `url` and `fetched_at_utc` are blank in [`raw/fetch_log.csv`](raw/fetch_log.csv).
The two reports of the one-GP programme of 11-09-2024 (Khuneshwar, Solapur) were downloaded from
the same portal on 24 November 2026 (collection `sec_portal_2026_11`); for them the log gives the
report page and the time, and the file names end in the portal's number for the programme
(`_prog375`), added when the files were collected.
63 counting reports downloaded again later (file names stamped 18-06-2025 to 18-07-2025 by the portal; URL and time not recorded; collection `sec_counting_redownloads_2025`) were read with the others: 2 are committed as sarpanch-row extracts, as evidence for the 7 GPs joined across two spellings (see [What was changed](#what-was-changed-from-the-sources)), and the check `seat_aliases` confirms they release no row; 2 repeat a committed file byte for byte; 17 print only sarpanch contests already in the release and are listed, each with its reason, in `search_log/sources_not_used.csv`; 42 hold no sarpanch rows.
The RTI reservation rosters (`sarpanch_rti_reservations`) have their own sources, described in
[the roster section](#rti-sarpanch-reservation-rosters) at the end of this file.

| Report | What a row is | Columns used |
|---|---|---|
| Counting report | a candidate (or the NOTA count) in one contest | Election Program Name, LocalBody Name, Division, District, Taluka, Name of Contesting Candidate, Candidate Gender, Candidate Cast, Ward No., Ward Reservation, Total Votes Secured, SymbolName, Rank |
| Ward-Seat Details report | a seat in one programme, with its reservation and electors | Election Program Name, LocalBody Name, District, Taluka, Ward No, Ward Name, Reservation, Male / Female / Other Voters |
| Winning Counting report (608 and 1165 programmes) | the winner of one contest | used to decide ties and no-vote contests, and as a check |

Only sarpanch rows are deposited. A sarpanch row is a row of a programme whose name contains
"sarpan" that prints ward number 999, the SEC's number for the sarpanch seat, or that prints
another ward number for a seat the Ward-Seat report itself names for the sarpanch (its Ward Name
reads "SARPANCH PRABHAG", "SARPANCH WARD" and the like), or that prints the only ward number the
programme gives a GP whose seat row carries the whole GP's electors. The last kind is measured
against the ward-member Ward-Seat report of the same date, which is not deposited: only the sum of
the GP's member-ward electors is, with that download's name, sha256 and row numbers, in
[`extracted/member_gp_electors.csv`](extracted/member_gp_electors.csv). A seat row is taken when its electors are
within 2% of that sum, since a ward seat cannot hold the whole GP's electors; every GP considered,
admitted or not, is in [`checks/ward_number_seats.csv`](checks/ward_number_seats.csv) with its verdict (the programme prints the GP under several ward numbers: 47; the seat row carries the GP's electors: 40; the programme name prints no date to find the member report: 16; the seat row's electors differ from the GP's: 11; no member Ward-Seat report of the same date for the GP: 6).
A counting row of the second and third kinds must also print the seat's reservation. None is taken
where the programme prints a ward-999 seat or contest for the same GP, or names more than one ward
of the GP for the sarpanch. 169 seats (92 in the
"Second Phase G P Sarpanch General Election 16-10-2017" programme) and 128 contests (453 counting rows) come
in these ways; `ward_no_raw` keeps the printed number. How each committed file is held:

- **Unchanged** (`raw/sec/`): 30 counting reports (38.9 MB) and
  32 Ward-Seat reports (8.7 MB) that hold only sarpanch rows. Each is listed in
  `raw/fetch_log.csv` with its sha256; byte-identical repeats are listed with `duplicate_of`.
- **Sarpanch-row extracts** (`extracted/sec_sarpanch_rows/`): 19 counting reports,
  27 Ward-Seat reports and 2 winner reports also hold other rows, so the files
  themselves are not committed. Only their sarpanch rows are, with cells unchanged and an added
  `original_row_number` column. [`extracted/sarpanch_extracts.csv`](extracted/sarpanch_extracts.csv) gives each original's name, sha256,
  size and the rows kept and withheld. For these rows `original_*` describes a file that is not
  in the repository.
- **Examined, not used** ([`search_log/sources_not_used.csv`](search_log/sources_not_used.csv)): `CountingDataGP-Part1(2018-2020).xlsx`
  (5,360 sarpanch rows): consolidated workbook, not an SEC portal export; where a portal download prints the same contest, this workbook prints fewer rows; it has a Candidate Sub Category column that prints jati; and the 17 later
  counting downloads described above.
- Every file examined is listed, without local paths, in [`search_log/files_examined.csv`](search_log/files_examined.csv):
  the election programme it prints, its rows and sarpanch rows, and where it is held or why it
  is not deposited.

**File numbers are not a series.** The portal names every export of one day alike
(`Counting_Report_03_06_2023.xls`), and the browser adds `(1)`, `(2)`, ... to each further
download. The number is the order of download; it does not identify a programme, and the
numbers in `raw/sec/` do not run without breaks because the other downloads are held as extracts
or hold no sarpanch rows. Almost every file prints one election programme, which
`search_log/files_examined.csv` names.

| Report | File name stem | Downloads | Held unchanged | Held as sarpanch extract | No sarpanch rows, not deposited | Other |
|---|---|---|---|---|---|---|
| Counting | `Counting_Report_02_06_2023` | 4 | 0 | 1 | 3 | 0 |
| Counting | `Counting_Report_03_06_2023` | 93 | 27 | 12 | 54 | 0 |
| Counting | `Counting_Report_15_11_2023` | 2 | 1 | 0 | 1 | 0 |
| Counting | `Counting_Report_18_06_2025` | 54 | 0 | 1 | 42 | 11 |
| Counting | `Counting_Report_18_07_2025` | 7 | 0 | 1 | 0 | 6 |
| Counting | other names | 10 | 2 | 4 | 3 | 1 |
| Ward-Seat | `Ward_seat_details_report_03_02_2024` | 135 | 31 | 27 | 77 | 0 |
| Ward-Seat | `Ward_seat_details_report_15_11_2023` | 1 | 0 | 0 | 1 | 0 |
| Ward-Seat | other names | 1 | 1 | 0 | 0 | 0 |
| Winning Counting | other names | 3 | 0 | 2 | 1 | 0 |

## Tables

### `release/sarpanch_results.parquet`: one row per sarpanch seat event

A seat event is one GP in one SEC programme. The rows are the seats of the Ward-Seat reports,
with the counting report's contest attached where one exists, plus the seats found only in
counting reports. 58 columns.

| Column | Meaning |
|---|---|
| `state` | Maharashtra |
| `year` | Year of the programme, read from its name; null where the name prints no year |
| `programme_date` | Date printed in the programme name (dd-mm-yyyy), as a date; null where none is printed |
| `election_programme` | SEC election programme, as the Ward-Seat report spells it (single-spaced) |
| `election_programme_raw` | The programme name exactly as this row's source prints it |
| `election_type` | `By Election` where the programme name contains 'bye', else `General Election` |
| `election_duration` | The date as printed in the programme name, the event discriminator in the master's seat key |
| `district`, `block`, `gram_panchayat` | District, taluka and local body (GP), whitespace tidied; printed values in the `*_raw` columns |
| `tier`, `tier_local` | `gp_head`, `sarpanch` |
| `ward_no_raw` | The ward number printed for the seat: `999`, the SEC's number for the sarpanch seat, or another number where the SEC printed the sarpanch seat under a ward number (see Sources) |
| `seat_event_id` | Row identifier: sha1 of `original_sha256#original_row_number` (the SEC download as received and the row's place in it), first 12 hex digits. It does not change when the rows kept from a download change. All ids changed once, on 24 November 2026, from sha1 of `source_path#source_row_number`; no new id repeats an old one, and `checks/id_changes_2026-11-24.csv` maps old to new |
| `contest_id` | Links the seat to its rows in `sarpanch_candidates`: sha1 of `original_sha256#original_row_number` of the contest's first counting row, first 12 hex digits (changed with `seat_event_id`); null where no counting rows are attached |
| `reserved_raw` | The seat's reservation as printed in the Ward-Seat report, e.g. `B.C.C.(W)` |
| `reserved_caste_local` | The caste part of `reserved_raw` (`GEN`, `S.C.`, `S.T.`, `B.C.C.`) |
| `reserved_caste` | The seat's category: `NONE`, `SC`, `ST`, `BC` (B.C.C.). A property of the seat, never of the winner |
| `reserved_woman` | 1 if the seat is reserved for a woman (`(W)`), else 0 |
| `reserved_label`, `reserved_caste_scheme` | Pooled label (e.g. `BC Woman`); `sc_st_obc` |
| `reserved_raw_counting` | The reservation printed on the counting report's rows for the same seat |
| `reserved_source_conflict` | True where the Ward-Seat and counting reservations differ (both printed) |
| `electors_man`, `electors_woman`, `electors_other` | Electors for the seat as the Ward-Seat report prints them (Male / Female / Other Voters) |
| `in_ward_seat_report` | False for seats found only in counting reports |
| `result_in_source` | True where counting rows are attached; null where the seat's place name is shared (below) |
| `shared_place_name` | Two rows of one programme whose place names normalise to the same key; counting rows are not attached to either |
| `seat_candidates` | Distinct candidates (NOTA rows and repeated rows excluded); null for 2017 |
| `source_rows_in_contest` | Counting rows of the contest as printed, NOTA rows included |
| `winner`, `winner_basis` | Winner by rules W1 to W6 (below); `published` or `sole_candidate` |
| `winner_woman_from_candidates` | The winner's Candidate Gender cell in the counting report (1 woman, 0 man) |
| `votes`, `runner_up`, `runner_up_votes`, `margin` | Winner's votes; next candidate; their votes; the difference |
| `runner_up_tie` | Two or more candidates tie for second place; `runner_up` is then null |
| `nota_votes` | Votes on the NOTA row (2018 on) |
| `unopposed_from_candidates` | One distinct candidate and no votes on any row; the source prints no unopposed marker |
| `no_votes_recorded` | Every counting row of the contest shows 0 votes |
| `nota_ranked_first`, `winner_tie`, `candidate_row_repeated` | NOTA has the most votes; two candidates printed at rank 1; one candidate printed twice |
| `winner_report_agrees` | Where an SEC winner report covers the seat: it names the same winner |
| `script` | `latin` |
| `source_path`, `source_row_number`, `source_sha256` | The committed file the row was read from, its 1-based data row (header excluded), and the file's sha256 |
| `original_filename`, `original_sha256`, `original_row_number` | The SEC download as received; for extracts it is not committed (see Sources) |
| `result_source_path`, `result_source_row_number` | Where the winner is printed: the counting row, or the SEC winner report for winners taken from it |

### `release/sarpanch_candidates.parquet`: one row per counting-report row

Every sarpanch row of the counting report kept for each contest, NOTA rows included, so the table
reconciles row for row with its sources. 45 columns.

| Column | Meaning |
|---|---|
| `state, year, programme_date, election_programme(_raw), election_type, election_duration` | As in `sarpanch_results` |
| `division, district, block, gram_panchayat` | As printed, whitespace tidied; printed values in the `*_raw` columns |
| `tier, tier_local, ward_no_raw, contest_id` | As in `sarpanch_results` |
| `reserved_*` | The seat's reservation as printed on the counting row (`Ward Reservation`), read as in `sarpanch_results` |
| `candidate_name` | Candidate as printed, whitespace tidied; null on NOTA rows and on every 2017 row (see Known issues) |
| `candidate_name_raw` | The name cell exactly as printed |
| `candidate_name_placeholder` | True on 2017 rows, where the name cell prints `NOTA` |
| `nota_tally` | True on the None-of-the-above row; null for 2017, where the file does not mark it |
| `candidate_row_repeated` | The same name, votes and rank printed twice in one contest |
| `candidate_woman_raw, candidate_woman` | Candidate Gender as printed; 1 Female, 0 Male, null otherwise |
| `candidate_caste_raw, candidate_caste` | Candidate Cast as printed (the person's category); `NONE`, `SC`, `ST`, `BC` |
| `votes, candidate_rank` | Total Votes Secured; Rank, as printed |
| `elected` | True for the winner by rules W1 to W6; false for other candidates; null where no winner is named and on NOTA rows |
| `no_votes_recorded` | Every row of the contest shows 0 votes |
| `symbol_raw` | SymbolName as printed |
| `script, source_path, source_row_number, source_sha256, original_*` | As in `sarpanch_results` |

## Winners

| Rule | Contests | When | Winner |
|---|---:|---|---|
| W1 | 11,900 | votes recorded; the rank-1 row is a candidate | that candidate (`published`) |
| W2 | 1 | votes recorded; the NOTA row has the most votes | null |
| W3 | 1,087 | no votes on any row; one distinct candidate | that candidate (`sole_candidate`) |
| W4 | 36 | no votes on any row; two or more distinct candidates | the SEC winner report's winner where one covers the contest, else null |
| W5 | 3,993 | 2017 (names not printed) | null |
| W6 | 19 | two or more candidates printed at rank 1 | the SEC winner report's winner where one covers the contest, else null |

## What was changed from the sources

Every value that differs from its source cell keeps the printed value in a `*_raw` column, and
every rule is counted in [`checks/changes.csv`](checks/changes.csv) (72 rules). Rows not
released are listed in [`checks/dropped_rows.csv`](checks/dropped_rows.csv) with the copy that was kept;
reservation, gender and caste readings are in `checks/*_vocabulary.csv`; the place-name
aliases used to join reports are in [`manual/aliases.csv`](manual/aliases.csv) (printed names are not changed).
7 GPs of 2018 are printed under one spelling in the counting download and another
in the Ward-Seat report (Nanha and Nanha (Mangli), for example). They are joined as one seat under the
Ward-Seat spelling (level `seat` in the alias file, whose two columns hold programme, district, taluka and GP as
the build normalizes them), because a later download of the same counting report prints the same rows under that
spelling. The check `seat_aliases` compares the rows of each pair in the two downloads cell by cell.

| Rule | Table | Column | Printed | Released | Rows |
|---|---|---|---|---|---|
| R4 | source rows (counting) | row selection | rows of a sarpanch programme that are not sarpanch rows (ward 999; a ward the Ward-Seat report names for the sarpanch; or the one ward of a GP whose seat row carries the GP's electors) | withheld (not deposited) | 5,808 |
| R4 | source rows (ward_seat) | row selection | rows of a sarpanch programme that are not sarpanch rows (ward 999; a ward the Ward-Seat report names for the sarpanch; or the one ward of a GP whose seat row carries the GP's electors) | withheld (not deposited) | 317 |
| R12 | sarpanch_results | row selection | a GP printed under one ward number other than 999, no ward-999 or named row, its row's electors within 2% of the GP's electors in the ward-member Ward-Seat report of the same date (extracted/member_gp_electors.csv) | taken as the sarpanch seat; ward_no_raw keeps the printed number | 40 |
| R5 | source rows | row selection | no district, taluka or GP name in the source row | dropped; listed in dropped_rows.csv | 4 |
| R5 | source rows | row selection | same contest in another download (identical rows) | dropped; listed in dropped_rows.csv | 47,060 |
| R6 | sarpanch_candidates | election_programme | programme printed with a different spelling or spacing in another file | the Ward-Seat report's spelling; this row's own in election_programme_raw | 11 |
| R9 | sarpanch_candidates | programme_date, year, election_type, election_duration | programme name | read from the programme name | 66,408 |
| R9 | sarpanch_candidates | programme_date | programme name without a dd-mm-yyyy date | nan | 1,401 |
| R9 | sarpanch_candidates | year | programme name without a year | nan | 0 |
| R6 | sarpanch_candidates | division | edge, repeated or embedded whitespace (tabs, newlines) | single spaces, trimmed; printed value in division_raw | 5 |
| R6 | sarpanch_candidates | district | edge, repeated or embedded whitespace (tabs, newlines) | single spaces, trimmed; printed value in district_raw | 0 |
| R6 | sarpanch_candidates | block | edge, repeated or embedded whitespace (tabs, newlines) | single spaces, trimmed; printed value in block_raw | 0 |
| R6 | sarpanch_candidates | gram_panchayat | edge, repeated or embedded whitespace (tabs, newlines) | single spaces, trimmed; printed value in gram_panchayat_raw | 0 |
| R8 | sarpanch_candidates | reserved_caste, reserved_woman | GEN | NONE, 0 | 16,480 |
| R8 | sarpanch_candidates | reserved_caste, reserved_woman | GEN(W) | NONE, 1 | 14,419 |
| R8 | sarpanch_candidates | reserved_caste, reserved_woman | B.C.C. | BC, 0 | 7,371 |
| R8 | sarpanch_candidates | reserved_caste, reserved_woman | S.T. | ST, 0 | 7,180 |
| R8 | sarpanch_candidates | reserved_caste, reserved_woman | B.C.C.(W) | BC, 1 | 6,654 |
| R8 | sarpanch_candidates | reserved_caste, reserved_woman | S.T.(W) | ST, 1 | 6,377 |
| R8 | sarpanch_candidates | reserved_caste, reserved_woman | S.C. | SC, 0 | 4,059 |
| R8 | sarpanch_candidates | reserved_caste, reserved_woman | S.C.(W) | SC, 1 | 3,868 |
| R8 | sarpanch_candidates | reserved_caste_local | reserved_raw | reserved_raw without the (W) suffix | 66,408 |
| R6 | sarpanch_candidates | candidate_name | edge or repeated whitespace | trimmed; printed value in candidate_name_raw | 1 |
| R1 | sarpanch_candidates | candidate_name | NOTA (every 2017 row) | null; candidate_name_placeholder = true | 15,872 |
| R1 | sarpanch_candidates | nota_tally | (2017) | nan | 15,872 |
| R2 | sarpanch_candidates | candidate_name, nota_tally | NOTA (2018 on) | candidate_name null; nota_tally = true | 12,056 |
| R8 | sarpanch_candidates | candidate_woman | Female | 1 | 20,011 |
| R8 | sarpanch_candidates | candidate_woman | Male | 0 | 18,450 |
| R8 | sarpanch_candidates | candidate_woman | Other | nan | 19 |
| R11 | sarpanch_candidates | candidate_woman, candidate_caste | (blank) on 2017 rows | nan | 15,872 |
| R11 | sarpanch_candidates | candidate_woman, candidate_caste | (blank) on NOTA rows | nan | 12,056 |
| R8 | sarpanch_candidates | candidate_caste | GEN | NONE | 14,331 |
| R8 | sarpanch_candidates | candidate_caste | B.C.C | BC | 9,710 |
| R8 | sarpanch_candidates | candidate_caste | ST | ST | 9,528 |
| R8 | sarpanch_candidates | candidate_caste | SC | SC | 4,911 |
| R7 | sarpanch_candidates | votes, candidate_rank | text | integer | 66,408 |
| R7 | all tables | every cell of .xls/.xlsx sources | spreadsheet number | whole numbers written without .0 | 68,102 |
| R3 | sarpanch_candidates | candidate_row_repeated | same name, votes and rank printed twice in one contest | flag true on each copy | 59 |
| R3-W1 | sarpanch_results | winner | (contest) | votes recorded; the rank-1 row is a candidate: winner as published | 11,900 |
| R3-W2 | sarpanch_results | winner | (contest) | votes recorded; NOTA has the most votes: winner null | 1 |
| R3-W3 | sarpanch_results | winner | (contest) | no votes on any row; one distinct candidate: that candidate (sole_candidate) | 1,087 |
| R3-W4 | sarpanch_results | winner | (contest) | no votes on any row; two or more distinct candidates: null unless an SEC winner report names one | 36 |
| R3-W5 | sarpanch_results | winner | (contest) | 2017: names not in the source: winner null | 3,993 |
| R3-W6 | sarpanch_results | winner | (contest) | two or more candidates printed at rank 1: null unless an SEC winner report names one | 19 |
| R3 | sarpanch_results | winner, winner_basis, result_source_path | (contest) | taken from the SEC winner report (608 and 1165 programmes) | 4 |
| R6 | sarpanch_results | election_programme | programme printed with a different spelling or spacing in another file | the Ward-Seat report's spelling; this row's own in election_programme_raw | 18 |
| R9 | sarpanch_results | programme_date, year, election_type, election_duration | programme name | read from the programme name | 20,778 |
| R9 | sarpanch_results | programme_date | programme name without a dd-mm-yyyy date | nan | 839 |
| R9 | sarpanch_results | year | programme name without a year | nan | 9 |
| R6 | sarpanch_results | district | edge, repeated or embedded whitespace (tabs, newlines) | single spaces, trimmed; printed value in district_raw | 0 |
| R6 | sarpanch_results | block | edge, repeated or embedded whitespace (tabs, newlines) | single spaces, trimmed; printed value in block_raw | 0 |
| R6 | sarpanch_results | gram_panchayat | edge, repeated or embedded whitespace (tabs, newlines) | single spaces, trimmed; printed value in gram_panchayat_raw | 1,672 |
| R8 | sarpanch_results | reserved_caste, reserved_woman | GEN | NONE, 0 | 4,798 |
| R8 | sarpanch_results | reserved_caste, reserved_woman | GEN(W) | NONE, 1 | 4,705 |
| R8 | sarpanch_results | reserved_caste, reserved_woman | B.C.C.(W) | BC, 1 | 2,428 |
| R8 | sarpanch_results | reserved_caste, reserved_woman | B.C.C. | BC, 0 | 2,412 |
| R8 | sarpanch_results | reserved_caste, reserved_woman | S.T.(W) | ST, 1 | 2,158 |
| R8 | sarpanch_results | reserved_caste, reserved_woman | S.T. | ST, 0 | 2,013 |
| R8 | sarpanch_results | reserved_caste, reserved_woman | S.C.(W) | SC, 1 | 1,145 |
| R8 | sarpanch_results | reserved_caste, reserved_woman | S.C. | SC, 0 | 1,119 |
| R8 | sarpanch_results | reserved_caste_local | reserved_raw | reserved_raw without the (W) suffix | 20,778 |
| R10 | sarpanch_results | (join) | district, taluka or GP printed differently in the Ward-Seat and counting files | joined through data/manual/aliases.csv; printed names unchanged | 567 |
| R3 | sarpanch_results | winner_woman_from_candidates | the winner's Candidate Gender cell in the counting file | copied to the seat row | 12,991 |
| R3 | sarpanch_results | runner_up | two or more candidates tie for second place | null; runner_up_tie = true; runner_up_votes kept | 20 |
| R3 | sarpanch_results | unopposed_from_candidates | one distinct candidate and no votes on any row | true | 1,087 |
| T-workbook | sarpanch_rti_reservations | roster_year, reserved_caste, reserved_woman | workbook_column, workbook_value_raw | round and pooled reservation codes | 6,732 |
| SEC-EXPIRY-WS | gp_expiry | lbid | see lbid_raw | collapse surrounding/internal whitespace | 27,832 |
| SEC-EXPIRY-WS | gp_expiry | panchayat | see panchayat_raw | collapse surrounding/internal whitespace | 27,832 |
| SEC-EXPIRY-WS | gp_expiry | panchayat_marathi | see panchayat_marathi_raw | collapse surrounding/internal whitespace | 27,832 |
| SEC-EXPIRY-WS | gp_expiry | district | see district_raw | collapse surrounding/internal whitespace | 27,832 |
| SEC-EXPIRY-WS | gp_expiry | block | see block_raw | collapse surrounding/internal whitespace | 27,832 |
| SEC-EXPIRY-DATE | gp_expiry | expiry_date | expiry_day_raw / expiry_month_raw / expiry_year_raw | calendar date or null with date_issue | 27,832 |

## Known issues

These are properties of the files as received. The values come from the SEC's servers and
may be wrong where those are.

- **2017: no candidate names.** All 15,872 counting rows of 2017 print `NOTA` in the
  candidate-name column and leave gender and caste blank. Names are released as missing; the
  file does not mark which row, if any, is the NOTA count, so no 2017 winner is named.
- **Seats without counting rows.** 3,744 seats in the Ward-Seat reports
  have no counting rows in these files (by year in the README).
- **Rows withheld.** 6,141 rows inside sarpanch-named programmes print
  a ward number other than 999 and are not sarpanch rows by the rule above (5,717 of them in the
  7 Oct 2017 "First Phase" programme). They are not deposited. Compared with the Ward-Seat
  reports, contest by contest ([`checks/withheld_contests.csv`](checks/withheld_contests.csv)), 1,017 withheld counting
  contests are 923 ward-member contests (the GP has several wards printed, its sarpanch contest is
  printed separately, or the votes fit the ward's electors in the ward-member Ward-Seat report of the same
  date), 84 that cannot be placed (the seat report names several wards of the GP for the sarpanch: 3; no member report of the same date for the ward: 81; 81 of them in the
  First Phase), and
  10 that may be sarpanch contests (their votes exceed what the ward's electors can cast for its
  seats, or fit both the ward's and the GP's). These 10 are not released: none has a seat row that
  carries the GP's electors in the member report of the same date, which the rule above requires. Most are in
  GPs listed in [`checks/ward_number_seats.csv`](checks/ward_number_seats.csv) as "the seat row's electors differ from the GP's",
  where the Ward-Seat report prints one ward's electors for a contest whose votes point to the whole GP; the
  SEC files do not settle which is right. Votes in a sarpanch contest come to a median
  84% of the GP's electors
  ([`checks/withheld_contests_benchmark.json`](checks/withheld_contests_benchmark.json)); the withheld First Phase contests come to
  24% of the GP's electors and 81% of their ward's.

| Programme | Rows withheld | Ward numbers printed |
|---|---|---|
| First Phase G P Sarpanch General Election 07-10-2017 | 5,717 | 1, 2, 3, 4, 5, 6 |
| Second Phase G P Sarpanch General Election 16-10-2017 | 168 | 1, 2, 3, 4, 6 |
| GP Sarpanch Election Date-26-09-2018 | 34 | 1, 2, 3, 4, 5, 6 |
| Sarpanch General Election Gramapanchayt Date 24-02-2019 | 15 | 1, 2, 3 |
| Pune and Solapur 3 GP Gen Election Grampanchayat for Sarpanch Date 24-02-2019 | 5 | 1, 2, 3 |
| 557 Grampanchayat Sarpanch General Election Date 24-03-2019 | 10 | 1, 2, 3 |
| Sarpanch Bye Election in June 2019 | 19 | 1, 2, 3 |
| 112 Grampanchayt General Election for Sarpanch Date 08-12-2019 | 10 | 1, 2, 3 |
| 1165 Grampanchayat Sarpanch General Election Poll Date 13-10-2022 | 10 | 1, 3, 4, 5 |
| 608 Grampanchayat Sarpanch General Election Poll Date 18-09-2022 | 4 | 1 |
| 735 Gram Panchayat Sarpanch General Election Date 26-12-2017_Copy | 18 | 1, 2, 3, 4 |
| 317 Gram Panchayat Sarpanch General Election Date 25-02-2018 | 2 | 1 |
| sarpanch Bye Election 2018 | 4 | 1, 2, 3 |
| May 2018 Gram panchayat sARPANCH General Election | 22 | 1, 2, 3, 4, 5 |
| May 2018 - Gram panchayat SARPANCH Bye Election | 42 | 1, 2, 3 |
| 2 nd Program May 2018 Gram panchayat Sarpanch General Election | 4 | 1 |
| GP Bye Sarpanch Election Date- 26-09-2018 | 6 | 1, 2, 3 |
| Sarpanch Bye Election Date- 24-03-2019 | 13 | 1, 2, 3 |
| 146 Grampanchayt Sarpancha General Election Date 23-06-2019 | 6 | 1, 2, 3 |
| 67 Grampanchayt General Sarpancha Election Date 31-08-2019 | 12 | 1, 2, 3 |
| Sarpanch Bye Election Date 08-12-2019 | 14 | 1, 2, 3 |
| 34 Grampanchayat Sarpanch General Election Date 09-01-2020 | 5 | 1, 2, 3, 4 |
| Gram Panchayat Sarpanch General Election 07-10-2017 Fist Phase | 1 | 1 |

- **Programmes without a date.** 839 seats are in programmes whose name prints no full
  date (9 with no year); 34 of them share district, taluka, GP and
  year with another such seat.
- **Shared place names.** 6 seat rows have place names that normalise to one
  key within a programme; counting rows are not attached to them.
- **Spelling twins.** 7 GPs printed under two spellings are joined (see
  [What was changed](#what-was-changed-from-the-sources)). 7 seats are still found only in counting reports, all of 2017. [`checks/alias_review.csv`](checks/alias_review.csv) lists 6 of them whose name is close to a Ward-Seat seat of the same programme and district; the list uses a name-similarity threshold and can miss a pair. They are not joined, because no committed download prints them under the Ward-Seat spelling and 2017 counting rows print no candidate names to compare. Such a GP may appear twice: as a seat found only in counting reports and as a Ward-Seat seat without counting rows.
- **Ties and no-vote contests.** 19 contests print two candidates at rank 1;
  1,291 contests show 0 votes on every row; 20 seats have a tie for
  second place.

## Checks

Generated by `make checks`. An `external` check compares with a record outside the release; an
`internal` one shows the release agrees with its own sources. `info` reports a count.
[`checks/hand_check.csv`](checks/hand_check.csv) lists 30 seeded-random rows for a person to compare with
the source file; its `verdict` column is filled in by hand.

| Check | Appeals to | Status | Result |
|---|---|---|---|
| `row_accounting` | internal | pass | 110 of 110 committed source files balance: sarpanch rows recounted from each file = released + evidence-only (winner reports) + dropped. |
| `seat_aliases` | internal | pass | 7 of 7 GPs joined across two spellings (manual/aliases.csv, level seat): the released rows under the counting spelling equal, cell for cell, the rows another committed download prints under the Ward-Seat spelling; rows released from evidence-only downloads: 0. |
| `ward_number_seats` | internal | pass | 40 of 40 seats taken on their electorate (checks/ward_number_seats.csv) are released with the electors their Ward-Seat row prints, within 2% of the GP's member-report electors of the same date in extracted/member_gp_electors.csv; 80 GPs considered and withheld. |
| `provenance` | internal | pass | 87,186 rows and 12,991 winner rows reopened at source_path and row: 0 hash, 0 value, 0 original-row and 0 winner mismatches. |
| `keys` | internal | pass | candidate rows unique on source_path + source_row_number; seat_event_id unique; every seat has a source_path; every contest_id on a seat exists among the candidates. |
| `column_names` | internal | pass | central docs/naming.md rules: 0 violations in both tables. |
| `allowed_values` | internal | pass | values outside the master's enums: none. |
| `reservation_ward_seat_vs_counting` | internal | info | Seats where both the Ward-Seat report and the counting file print a reservation code: 17,028; they differ on 0. |
| `winner_vs_sec_winner_report` | external | info | SEC winner reports (608 and 1165 programmes) name the same winner as rules W1 and W3 for 1,692 of 1,692 seats they cover. |
| `women_share_by_category` | external | info | Share of seats reserved for women within each category: BC 50.2%, NONE 49.5%, SC 50.6%, ST 51.7%. |

<!-- rosters:start -->

## RTI sarpanch reservation rosters

`release/sarpanch_rti_reservations.parquet`: one row per gram panchayat (GP) per reservation round,
giving the category the sarpanch seat was reserved for. 20,102 rows, 5,605 GPs in
91 talukas of 18 districts, rounds 1995 to 2020. GP counts use distinct district, block and GP name combinations.
The same GP can have multiple spellings or scripts. Use `sarpanch_results` for the
reservation at election time. The roster describes rounds and can overlap election records.

### Coverage and workbook additions

[Priyadarshi Amar’s workbook extract](manual/rti_rosters/reservation_data.csv) supplies
6,732 additional rows. `original_row_number` starts at 1 after the header.
The extract retains the original period columns, geography, local body ID and expiry year.
The original admission log (`search_log/roster_rows_not_admitted.csv`) describes the
earlier document subset. Some entries came from result notifications. Workbook provenance
does not identify a particular notification or page. The workbook's 2021-25 column
maps to round 2020. [Exclusions](checks/roster_exclusions.csv) retain 68
nonblank cells with missing geography or uninterpretable category.

[Coverage](checks/sarpanch_coverage.parquet) crosses 27,813 distinct nonblank
workbook IDs with six rounds. The key is `lbid` and `roster_year`. Join on both after dropping null IDs from the roster. The workbook has
120 rows without IDs.
Geography and `expiry_year` describe the workbook snapshot. They do not establish
historical boundaries or the population eligible in any round. Do not divide the
number of observations by the snapshot size to estimate historical coverage.

| Round | Roster rows linked | Direct contests linked | Neither linked |
|---|---|---|---|
| 1995 | 1,518 | outside window | 26,295 |
| 2000 | 1,517 | outside window | 26,296 |
| 2005 | 3,012 | outside window | 24,801 |
| 2010 | 3,989 | outside window | 23,824 |
| 2015 | 4,482 | 6,953 | 17,787 |
| 2020 | 5,287 | 10,972 | 14,039 |

`roster_source` gives the provenance of the entry at that workbook row and round.
For document-only entries without a workbook row we require a unique Marathi name
within district and block. 297 roster rows lack an ID link.
`roster_category_known` requires a recorded category. `existence_evidence` is observed
if either source links, otherwise unknown. `selection_method` is direct for linked SEC
contests and unknown otherwise. Missing links cannot identify indirect elections.

`sec_match` requires a unique district, block and English GP name in the workbook and
one general election in 2017–19 for round 2015 or 2021–24 for round 2020. We fold case
and whitespace. Exclude by-elections and the ambiguous 2020 boundary. Status is
`matched`, `ambiguous`, `no_match` or `outside_window`. Join `seat_event_id` to
`sarpanch_results` for the reported election year and reservation.

Among the additions, `sec_check` records 1,726 agreements and
42 disagreements on category and women's reservation.
Other codes are `outside_sec_years`, `ambiguous`, `no_match` and `incomplete_sec`.
Retain both values when they differ. The scan checks below apply only to the original
document subset.

| District | Talukas | GPs | GP-rounds | Rounds |
|---|---|---|---|---|
| Amravati | 14 | 819 | 3,042 | 2005-2020 |
| Chandrapur | 4 | 201 | 606 | 2005-2020 |
| Dhule | 1 | 131 | 783 | 1995-2020 |
| Gadchiroli | 3 | 74 | 251 | 2005-2020 |
| Gondia | 2 | 120 | 412 | 2005-2020 |
| Kolhapur | 3 | 139 | 550 | 1995-2020 |
| Nagpur | 6 | 322 | 1,006 | 2005-2020 |
| Nanded | 2 | 95 | 286 | 2005-2020 |
| Nandurbar | 1 | 150 | 300 | 2010-2020 |
| Palghar | 8 | 470 | 1,201 | 2010-2020 |
| Parbhani | 1 | 118 | 335 | 2010-2020 |
| Raigad | 8 | 598 | 1,156 | 2005-2020 |
| Sangli | 3 | 160 | 364 | 2005-2020 |
| Satara | 11 | 1,504 | 8,500 | 1995-2020 |
| Solapur | 1 | 9 | 9 | 2020-2020 |
| Thane | 6 | 456 | 1,062 | 2005-2020 |
| Washim | 1 | 85 | 85 | 2020-2020 |
| Yavatmal | 16 | 154 | 154 | 2020-2020 |

| Round | GP-rounds | With a category |
|---|---|---|
| 1995 | 1,532 | 1,532 |
| 2000 | 1,535 | 1,535 |
| 2005 | 3,049 | 3,043 |
| 2010 | 4,061 | 4,052 |
| 2015 | 4,587 | 4,584 |
| 2020 | 5,338 | 5,338 |

### Sources

The RTI replies are scanned PDFs and photos: printed rosters (one row per GP, one column per
round), category lists, draw orders and draw minutes, and handwritten registers. They are
listed in [`manual/rti_rosters/documents.csv`](manual/rti_rosters/documents.csv) with their size and
sha256. The scans are not in this repository: several name private people (RTI applicants,
attendees at the draws, the children who drew the chits, phone numbers).

### How the data were made

1. **Typed workbook.** Research assistants read the RTI replies and typed the reservations into a
   workbook whose rows come from the SEC's list of GPs and term-expiry dates
   ([`manual/rti_rosters/workbook_rows.csv`](manual/rti_rosters/workbook_rows.csv), 3,014 rows used here). It has four
   round columns (2005-10, 2010-15, 2015-20, 2021-25), no 1995 or 2000 columns, and no page
   reference per row.
2. **Readings of the scans.** Every page carrying sarpanch reservations was then read again, from
   the scan, by AI models (Anthropic's Claude), each reader seeing only the scan. In Satara district
   every page was read twice, independently. Elsewhere a reading that agrees with the typed
   workbook counts as a check; a second independent reading was made wherever the reading and
   the workbook differ, wherever the workbook has no value, on every handwritten or degraded page,
   and on a random tenth of the pages of each district. Draw orders and minutes were read for the
   final category of each GP in each round, and their totals were checked against the counts the
   documents print. All readings, per document and page, are in
   [`manual/rti_rosters/document_readings.csv`](manual/rti_rosters/document_readings.csv).
3. **Settling each cell.** A value is released when the readings agree with each other and either
   agree with the typed value, or (where the workbook has none) two readings or one reading and
   the SEC's published reservation agree. A typed value is corrected only where two readings agree
   against it and the page was viewed, the SEC agrees with the readings, or the document's printed
   counts reconcile. Every decision is in [`manual/rti_rosters/settled_cells.csv`](manual/rti_rosters/settled_cells.csv), every
   page adjudication in [`manual/rti_rosters/adjudications.csv`](manual/rti_rosters/adjudications.csv), and every GP pairing made by
   hand in [`manual/rti_rosters/pairings.csv`](manual/rti_rosters/pairings.csv). Cells that do not settle are released without a
   value.
4. **Superseded draws.** Where a later draw replaced an earlier one in the same round (a re-draw
   after a court order, or the 2011 re-draws that raised women's seats to 50%), only the final draw
   is released. The draw events are in [`manual/rti_rosters/superseded_draws.csv`](manual/rti_rosters/superseded_draws.csv).

### How each value was checked

| `document_check` | Meaning | Rows |
|---|---|---|
| `two_readings` | two independent readings of the scan agree | 10,944 |
| `workbook_only` | Priyadarshi Amar’s workbook, no page-level verification claimed | 6,732 |
| `reading_agrees_workbook` | one reading of the scan agrees with the typed workbook | 1,612 |
| `not_read` | typed value kept; no reading covers this cell | 415 |
| `corrected` | the typed value was corrected from the document (see `correction_reason`, `correction_source`) | 279 |
| `reading_and_sec` | one reading of the scan agrees with the SEC's published reservation | 72 |
| `page_viewed` | readings settled by viewing the page | 22 |
| `document_prints_no_category` | the document prints no category for this round | 13 |
| `one_reading_degraded_page` | typed value kept; one reading on a degraded page agrees, no second reading | 8 |
| `unsettled` | released without a value: the readings or the documents disagree | 5 |

### Blind check

A random sample of 150 document-subset cells (seed 20261114), stratified by how each value was
checked (corrected values 30, handwritten pages 30, one reading agreeing with the workbook 20, values from the readings only 30, SEC-backed or page-viewed 10, two readings 30), was read again from the scans by fresh AI
readers who saw no released, typed or earlier values. 141 agree in full; 9 agree on
the caste category where the pages shown carry no women's draw; 0 disagree. With no error in 150 cells, the error rate is below 2.0% at 95% confidence.
The sample and every answer are in [`checks/roster_spot_check.csv`](checks/roster_spot_check.csv). The check was made by AI
readers, not by a person.

Within the document subset, where the SEC's published reservation for the 2017-2024 elections can be matched to a GP and
round, the released value agrees with it in 1,866 of 1,877 cells.

### Columns

39 columns.

| Column | Meaning |
|---|---|
| `lbid` | Local body ID from the workbook snapshot, null without a unique link. Join to the coverage table using lbid and roster_year. |
| `district`, `block`, `gram_panchayat` | District, taluka and GP, whitespace tidied; typed values in the `*_raw` columns. For GPs not in the workbook, the name as the document prints it (Devanagari, `script` = `devanagari`) |
| `gram_panchayat_devanagari` | The GP's Devanagari name, from the workbook or the document |
| `tier`, `tier_local` | `gp_head`, `sarpanch` |
| `roster_year` | The reservation round as a year: 1995, 2000, 2005, 2010, 2015, 2020. No election year is assigned |
| `workbook_column`, `roster_year_basis` | The workbook column the value was typed in (null for values from the readings only); `workbook_column` or `document` |
| `round_scope` | `partial` where the document lists only some categories for the round (values only for the GPs it lists), `unknown` for workbook-only entries, otherwise `all` |
| `reserved_raw` | The value as typed in the workbook (after any correction), or as read from the document |
| `reserved_caste_local`, `reserved_caste` | `GEN`, `BCC`, `SC`, `ST`; pooled `NONE`, `BC`, `SC`, `ST`. A property of the seat |
| `reserved_woman` | 1 women's seat, 0 not; null where the document gives the caste category only |
| `reserved_label`, `reserved_caste_scheme` | Pooled label (e.g. `SC Woman`); `sc_st_obc` |
| `workbook_value_raw` | The value the research assistants typed, before any correction |
| `transcription_corrected`, `correction_reason`, `correction_source` | Whether the typed value was corrected; why; the document and page |
| `document_check`, `document_check_detail` | How the released value was checked against the RTI document (see *How each value was checked*) |
| `workbook_remarks` | The research assistants' remark on the row, if any |
| `transcription` | `priyadarshi_workbook` (additional entries), `workbook_2023` (typed by research assistants) or `rti_reading_2026` (from the scan readings only) |
| `source_path`, `source_row_number`, `source_sha256`, `original_row_number` | The committed file and row the value comes from; its hash; the row in the original workbook |
| `rti_documents`, `rti_document_kind`, `provenance_level` | The RTI replies for this taluka (see `manual/rti_rosters/documents.csv`); their kind; `document` or `workbook` |
| `sec_check`, `sec_event_id` | For workbook additions only, comparison status and the matching SEC seat_event_id. See coverage below. |

### What was changed from the sources

Every rule is counted in [`checks/roster_changes.csv`](checks/roster_changes.csv); typed spellings and how each is read
are in [`checks/roster_vocabulary.csv`](checks/roster_vocabulary.csv).

- 279 typed values are corrected from the documents, in 48 groups
  ([`manual/corrections.csv`](manual/corrections.csv): old value, new value, reason, document and page). The typed
  value stays in `workbook_value_raw`.
- 3,233 values come from the readings only (rule T5).
- 3 workbook rows are withheld because they duplicate another row
  ([`manual/rti_rosters/withheld_workbook_rows.csv`](manual/rti_rosters/withheld_workbook_rows.csv)).
- 5 typed values are released without a category because the readings or the documents
  disagree with them, and 191 further GP-rounds from the readings are not released
  ([`checks/roster_unsettled.csv`](checks/roster_unsettled.csv)).

### Known issues

- Readings and the blind check were made by AI models. The corrections record this in their
  `reviewer` field.
- 119 values give the caste category without the women's reservation (`reserved_woman` null): lists that
  name the caste only, and Panvel's 2010-15 table, which prints no women's marks.
- 777 values come from rounds the document lists only in part (`round_scope` = `partial`); GPs the
  list does not name have no row for that round.
- Tala, 2010-15: the 4 November 2011 re-draw lists five GPs as women's seats, while the 2020 minutes
  say two of them held no women's seat in 2010-15 or 2015-20. Whether the re-draw took effect is
  not settled; the five cells are released without a category. The 2011 re-draws of Dharmabad and
  Parbhani are released as final; no document here contradicts them.
- 415 typed values have no reading behind them (`not_read`): the RTI pages for those
  cells were not found among the replies held.
- Mokhada's "previous term" columns print no years; they are not released.
- GPs that are not in the workbook carry the name the document prints, in Devanagari.

### Files

| File | What it holds |
|---|---|
| `manual/rti_rosters/workbook_rows.csv` | the typed workbook rows, unchanged |
| `manual/corrections.csv` | every correction to a typed value |
| `manual/rti_rosters/settled_cells.csv` | one row per GP and round: every reading, the verdict and its basis |
| `manual/rti_rosters/document_readings.csv` | the readings per document and page |
| `manual/rti_rosters/adjudications.csv` | every disagreement settled on the page |
| `manual/rti_rosters/pairings.csv` | GP names paired to workbook rows by hand or by rule |
| `manual/rti_rosters/withheld_workbook_rows.csv` | duplicate workbook rows not released |
| `manual/rti_rosters/superseded_draws.csv` | draws replaced by a later draw |
| `manual/rti_rosters/documents.csv` | the RTI replies: file name, kind, size, sha256 |
| `checks/roster_*.csv` | ledgers: changes, vocabulary, unsettled cells, the blind check |

<!-- rosters:end -->

## Direct and indirect election of the sarpanch

The [2020 amendment](raw/legislation/act_2020_ii.pdf), sections 5 and 12, returned the selection of the sarpanch to the elected council. It preserved the direct procedure for elections already ordered or underway. The [2022 amendment](raw/legislation/act_2022_xlii.pdf) restored direct elections effective July 27, 2022. An intervening council election can therefore fall outside the direct sarpanch returns. When linking two direct elections, check the individual GP’s intervening election history.

The archived texts come from the [Maharashtra government document archive](https://cdnbbsr.s3waas.gov.in/s36a4cbdaedcbda0fa8ddc7ea32073c475/uploads/2025/02/2025021079046922.pdf) and the [Bombay High Court legislation archive](https://bombayhighcourt.gov.in/bhc/libweb/legislation/acts/Stateact/2022acts/2022.42.pdf).


## Candidate GP links

`release/gp_link_candidates.parquet` has one row per exact printed district, block, and GP name shared by two ordinary election years (2017–2022 or 2018–2023). Both endpoint years and all three place names form the row key. The file covers only exact spellings. For ambiguity and intervening-event checks, letter case, Unicode representation, and whitespace may vary. Numbers, punctuation, and village-name qualifiers remain significant.

`from_event_ids` and `to_event_ids` identify the ordinary SEC returns at the endpoints. A pipe separates IDs when several records match. Every ID, including those in the three evidence fields below, joins to `seat_event_id` in `sarpanch_results.parquet`, which records the SEC programme, source file, row, and reported quota.

| Disposition, in order of precedence | Evidence |
|---|---|
| `ambiguous_endpoint` | An endpoint year has multiple ordinary events under the normalized place name, or the return flags a shared place name. |
| `conflicting_quota` | The ward-seat and counting reports disagree on an endpoint reservation. |
| `intervening_event` | At least one other event certainly falls between the endpoints. Its ID appears in `intervening_general_ids` or `intervening_by_election_ids`. |
| `unresolved_event_order` | Another event could fall within the interval. Its ID appears in `uncertain_order_ids`. |
| `candidate` | Both endpoints are unique, with no recorded interruption or unresolved event order. Geographic and mandate continuity require separate evidence. |

A programme date fixes the day. A year alone allows any date within that calendar year. An undated programme can overlap either interval. Blank evidence fields for ambiguous or conflicting endpoints indicate that chronology was not assessed. For example, SEC returns for Ropale Kh. in Madha block, Solapur, occur in October 2017, September 2018, and December 2022. The middle return puts the apparent 2017–2022 pair in `intervening_event`.

The returns omit indirectly elected heads in some programmes. Delayed elections, new GPs, name changes and boundary changes also affect continuity. Candidate status alone cannot establish the next election, length of service, or an unchanged electorate. Run `python -m local_elections_maharashtra.build.gp_link_candidates` after building the sarpanch returns to reproduce the file.

## Year-first tables

Use [catalog.csv](release/catalog.csv) to select one office and record type across
years. Paths are relative to this catalog. Each entry points back to a source
table relative to the repository root. The original tables also support the
national imports. Appending them to the annual views would count observations twice.

The year follows the original election programme. The annual files contain 20,776 of
20,785 sarpanch events. Nine lack a year and remain in the original results only.
The historical RTI file uses roster rounds, including rounds
without an identified election. The linkage/ pairs are possible matches across
years. Check disposition before using a link.

Village rows keep the original Parquet schema, including placeholders and NOTA
tallies in the candidate files. Mumbai covers only the municipal corporation.
The converted CSV columns are strings to preserve spelling, blank fields and
leading zeros. Cast numeric values after checking the source dictionary.
In particular the 2007 table describes seats and the 2026 file lists winners.
Neither is an inventory of all candidates.

Run `make catalog` to derive the views from the released tables and `make manifest`
to update the full inventory after a deliberate change. `make data` does both.
`make check` compares every included cell to the originals and checks the exclusion count.

## Thane 2017

The [December 18, 2017 Gazette 62](raw/rti/thane_2017_gazette_62_redacted.pdf)
reports elected members for the December 13 poll. The tables extract the
reservation printed in column 5. The original includes names and addresses.
The public PDF removes those two columns. The remaining five columns and
page numbering are preserved. The private original is registered by its
SHA-256 under `GazetteSearch.pdf`. To reproduce the public copy from that
original in a checkout without the output, run
`.venv/bin/python -m local_elections_maharashtra.collect.thane /path/to/GazetteSearch.pdf`.
The script compares all five retained cells in every row with the original
and rejects any remaining text in the last two columns.

| Office | PDF pages | Constituencies printed | Missing numbers within the sequence |
|---|---:|---:|---|
| [Zilla Parishad member](release/2017/zp_member_reservations.parquet) | 1–5 | 52 | 38 |
| [Panchayat Samiti member](release/2017/block_member_reservations.parquet) | 6–13 | 104 | 75, 76 |

Pages 4 and 11 skip these numbers. The publication gives no reason in the
tables. The unit is a constituency within the office and district for this poll.
Use `source_page` and `source_table_row` (both one-based, counting all three
header rows on pages 1 and 6) together with `constituency_number` in column 3.
`source_path` is repository-relative and `source_sha256` identifies the PDF.
Block names follow the merged labels in column 2. The legacy font distorts
some Marathi text. `constituency_text_raw` and `reservation_text_raw` are the
PDF text layer, unsuitable for exact geographic linkage. The parser matches
the reviewed label variants and stops on unknown labels.

`reserved_caste_local` distinguishes general (GEN), Scheduled Castes (SC),
Scheduled Tribes (ST) and the backward class of citizens (BCC). A value of 1
in `reserved_woman` means the category includes the women's reservation
marker. Zero means no such marker. Neither field codes the elected person.

## RTI source inventory

[Source inventory](manual/rti_rosters/source_inventory.csv) records each distinct
SHA-256, one original filename, bytes, PDF pages and copy count. The 102 files
include 78 distinct contents. Of those, 39 occur in the sarpanch roster document
manifest. The remaining files include other offices, workbook versions and
alternate scans. Manifest membership alone cannot establish new observations.
The Thane PDF has the original filename `GazetteSearch.pdf`.

For a deduplicated archive, point the command below at the 78 retained
files and add `--paths /path/to/maharashtra_paths.csv`. The private path
map links every original path to a retained file by SHA-256. The `copies`
column counts paths at intake. Keep the map outside the source folder.
For example, two paths for the expiry CSV point to one retained file.
The 24 PDFs in [raw/rti](raw/rti/) are earlier public extracts. Their
hashes identify the published copies. Compare the originals to the
inventory when restoring them.

With the original private folder, Poppler and a staging checkout without
the two projections or their log entries, run
`.venv/bin/python -m local_elections_maharashtra.collect.rti_sources "/path/to/maharashtra rti"`.
This rebuilds the inventory and [term fields](manual/rti_rosters/workbook_terms.csv)
after checking the workbook CSV hash and comparing every previously published field.
See [date interpretation](sec_expiry.md#workbook-dates). Ordinary builds use the
committed inputs. The source folder and working copies remain private.

## Kolhapur 2017

The February 28 gazettes list reservations alongside elected members.
Filter the [district](release/2017/zp_member_reservations.parquet) and
[block](release/2017/block_member_reservations.parquet) files on
`district == "Kolhapur"`. Constituency numbers restart for each office.
The block notice repeats the district title, but column 5 explicitly
identifies Panchayat Samiti constituencies.

| Office and source | Original pages | GEN | BCC | SC | Total | Of which marked for women |
|---|---:|---:|---:|---:|---:|---:|
| [Zilla Parishad](raw/rti/kolhapur_2017_zp_member.pdf) | 17–21 | 39 | 18 | 10 | 67 | 34 |
| [Panchayat Samiti](raw/rti/kolhapur_2017_block_member.pdf) | 21–29 | 78 | 37 | 19 | 134 | 68 |

The [manual readings](manual/kolhapur_2017.csv) use column 5 for the number
and column 6 for category and women's marker, following the [Thane codes](#thane-2017).
For example, district 67 reads सर्वसाधारण स्त्री (GEN, 1) and block 134
reads अनु. जाती (SC, 0). Count only data rows from one per public page.
Names remain in the constituency column of the scans. Block assignments and
raw text fields are unfilled. Serial continuity checks for skipped rows.
It cannot establish the accuracy of every category.

With the two original files in inventory order (district first) and the
public copies absent, run
`.venv/bin/python -m local_elections_maharashtra.collect.kolhapur "Zp Gazzet year 1997 to 2017.pdf" "Ps Gazzet year 1997 to 2017.pdf"`.
Run `make catalog` from the committed readings and PDFs. The earlier
rounds are indexed in the [source review](manual/rti_rosters/source_review.csv).

## Majalgaon 2017

The [ward table](release/2017/gp_ward_reservations.parquet) records categories
beside listed elected members. A women's marker describes the seat reservation.
The list alone cannot establish vacancies or how many women won.

| Printed date | Council entries | Wards | Members | Seats marked for women |
|---|---:|---:|---:|---:|
| October 7 | 44 | 137 | 358 | 198 |
| December 27 | 34 | 115 | 316 | 172 |

The [scan](raw/rti/majalgaon_2017_wards_redacted.pdf) covers original pages
2–23 up to the February heading. The private original and rebuild commands
are the same as for [2018](#majalgaon-2018). Count data rows from one per
page including council heads, skipping headers. On public page 12 the October
list ends at row 22 and December starts at row 23. Identify a ward within
this file by `schedule_date_raw`, `gp_number` and `ward_number`. Use
`source_page` and `source_table_row` to distinguish individual entries.

The [manual readings](manual/majalgaon_2017.csv) include council heads for
comparison only. October names are Marathi readings, with uncertain spellings.
December uses matched SEC English names. The two lists can overlap in name.
Do not assume 78 distinct councils. GEN, BCC, SC and ST follow the printed
categories. The member entries have no independent second transcription.

All 34 December head categories match the SEC general election file dated
December 26. The dates differ by one day for reasons we cannot establish.
The women's markers agree for 33 heads. For Talewadi, public page 14 row 2
reads सर्वसाधारण (general) and the SEC marks the head seat for women.
Both source values remain intact. The SEC comparison does not cover the
October list or validate any ward member.

## Majalgaon 2018

The [ward table](release/2018/gp_ward_reservations.parquet) records the seat
category for each listed elected member in the [February 2018 schedule](raw/rti/majalgaon_2018_wards_redacted.pdf)
from Majalgaon, Beed. It covers 80 entries across 30 wards in eight councils.
It cannot establish the number of vacancies or the coverage of earlier rounds.
The [manual transcription](manual/majalgaon_2018.csv) records the printed order.
The categories were read from the scans without an independent second
transcription. GEN, SC and BCC describe the listed category. A women's marker
sets `reserved_woman` to 1 regardless of the person's name.

Use `source_sha256`, `source_page` and `source_table_row` to locate an entry.
Count data rows from one on each page, including the head rows. Begin at
the February heading on page 1. The seven seats of Pimpri (Kh.) span
pages 3 and 4. `gp_number` is the printed serial and `ward_number` repeats
for multiple members. Council spellings use the corresponding SEC English names.
The public copy omits names and unrelated material. Its four pages correspond
to `original_page` 23–26 in the privately retained 26-page RTI response.
The inventory records its original hash under `Majalgaon, Beed (Grampanchayat).pdf`.

The scan heading reads 27/02/2018. The SEC program date is February 25.
Both fall in 2018. The distinction between these dates is unresolved.
All eight council head categories and women's markers agree with the SEC
general election returns. The head rows serve as a cross-check and do not
enter the ward release. This comparison cannot verify the member categories.

To reproduce the public excerpt with the original in a staging checkout without
the output, run `.venv/bin/python -m local_elections_maharashtra.collect.majalgaon "/path/to/Majalgaon, Beed (Grampanchayat).pdf"`.
Use `make catalog` to build the table from the reviewed readings.

## Thane member register

The [register extract](manual/thane_2017_register.csv) preserves columns 4–8.
Use year, district, tier and constituency number to join the
[district](release/2017/zp_member_officeholders.parquet) and
[block](release/2017/block_member_officeholders.parquet) tables to the
[reservation gazette](#thane-2017). Read the register as the list of seats.
The 156 entries dated December 14 match the gazette by number within office.
All three omitted numbers appear in the register with December 27 dates.
The register supplies no categories for those seats. The chronology explains
why the earlier publication could miss them. It gives no reason for the delay.

| Office | Seat | Constituency | Election or nomination date | Term start as printed |
|---|---:|---|---|---|
| District | 38 | शेलार | 27/12/2017 | 15/01/2017 |
| Block | 75 | शेलार | 27/12/2017 | 8/01/2018 |
| Block | 76 | कोलीवली | 27/12/2017 | 8/01/2018 |

The first row has `term_before_election=true`. Its formation date also precedes
the election. Both values remain as printed. Column 5 records election or
nomination, which can differ from polling day. Party is the registered affiliation.
Table and row numbers start at one and count headings. The original contains
personal information. To reproduce the public extract in an empty destination,
run `.venv/bin/python -m local_elections_maharashtra.collect.thane_register /path/to/रजिस्टर.docx`.

## Hingoli 2012

The [elected-member return](raw/rti/hingoli_2012_seats_redacted.pdf) lists
[50 district](release/2012/zp_member_seats.parquet) and
[100 block](release/2012/block_member_seats.parquet) constituencies.
Its pages 1–4 and 5–10 correspond to original pages 3–6 and 7–12.
The [seat transcription](manual/hingoli_2012_seats.csv) keeps the constituency
number even when the name is illegible (district 49). Treat Marathi spellings
as manual readings. The original contains names and addresses. Recreate the
image-only public copy with
`.venv/bin/python -m local_elections_maharashtra.collect.hingoli "/path/to/zp- ps mem. 2012.pdf"`
in a checkout without that output.

The [district reservation schedule](raw/rti/hingoli_2012_reservations_tables.pdf)
is dated November 18, 2011 for the 2012 round. Its pages are out of sequence.
The [transcription](manual/hingoli_2012_reservations.csv) counts only new
numbered entries on each page, skipping village lists continued from earlier
pages. The [reservations](release/2012/zp_member_reservations.parquet) use
the block in the return. Join on district, tier, year and constituency number.
District 18 has no visible category in the supplied schedule. The return
establishes the block seats but supplies no block reservation categories.

## Loha 2022

The [August 17 notice](raw/rti/loha_2022_08_tables.pdf) covers 32 councils in Loha,
Nanded. The [ward table](release/2022/gp_ward_reservations.parquet) has 256
seats in 102 wards. Use council, ward and `slot_in_ward` within this schedule.
The slot is the order of the category labels in a ward. It cannot identify a
person across sources. The odd page gives the written categories. The following
even page gives counts. The [two readings](manual/loha_2022_august.csv) preserve
both. SC, ST, BCC and GEN follow the [Thane definitions](#thane-2017).
The suffix `_W` marks a women's reservation. The ward number locates the row.

In 100 wards the labels reproduce every numeric category. In Bamani the written
list gives wards 2 and 3 two and one women's seats respectively. Page 6 gives
one and two. The release follows page 5 and flags all four seats in these wards
with `numeric_agreement=false`. For Palashi the general women's subtotal on
page 46 reads four. The ward entries sum to three and agree with page 45.
The check compares ward rows only. Both readings were made from the same packet
and may share errors.

The [June 21 summary](raw/rti/loha_2022_06_tables.pdf) lists 263 seats in 33 councils.
Its [totals](manual/loha_2022_june.csv) omit a separate BCC column. The 32
shared councils have matching seat totals. The August packet lacks Mangarul
(seven June seats). All 33 council names match the SEC head-election list for
Loha that year. This checks council coverage only. Do not count the June seats
again or substitute June categories for missing August ones.

### Loha carry-forward check

The [July 22 SEC amendment](https://mahasec.maharashtra.gov.in/Upload/PDF/Gp%20ward%20formation%20revised%20order%2022-07-2022.pdf#page=3),
paragraph 5, directs that SC and ST seats in the June 21 final ward arrangements
remain unchanged. The [council comparison](checks/loha_2022.csv) checks counts
against the August written labels. Of 32 shared councils, 31 retain both counts.
Equal totals cannot show whether the same wards retained the seats. Mangarul
has no August comparison. Run `make catalog` followed by
`.venv/bin/python -m local_elections_maharashtra.build.loha` to regenerate the check.

**Kaudgaon** has seven seats in both rounds. In the [June and draft tables](raw/rti/kaudgaon_2022_tables.pdf),
June ward 3 has one SC seat and one general women's seat. By the August 1
draft it has two general seats, one reserved for women. The
[August 17 notice](raw/rti/loha_2022_08_tables.pdf#page=59) and its count
sheet on page 60 agree with the draft. Ward 3 still has 376 residents,
including 256 SC residents, and covers houses 116–149 in both final notices.
This is a discrepancy with the carry-forward instruction. The documents do
not establish its cause or the category actually used at the poll. Keep each
reading as dated. The public extracts come from original June page 2 and
draft page 22. Recreate them with
`.venv/bin/python -m local_elections_maharashtra.collect.schedules --kaudgaon JUNE_PDF AUGUST_DRAFT_PDF`
in a checkout without the output.

**Women's reservations** account for 144 of 256 seats (56.25%).
All 32 councils have odd seat counts. Each reserves half rounded up.
The 22 seven-seat councils reserve four each, six nine-seat councils reserve
five each, and two councils each of sizes 11 and 13 reserve six and seven,
respectively. Rounding adds 16 seats above 128. This measures reservations.
It cannot establish how many women won.

## Gondia council categories

The [readable table](checks/gondia_categories.csv) contains 482 and 422 rows
from two workbooks dated March 12 and 13, 2021. Dates identify the files.
The category header alone cannot establish a seat reservation or election
year. Among 355 shared sheet and trimmed council labels, two differ on the
women's marker. Preserve both readings. The 904 rows represent repeated evidence.

Use file hash, sheet and Excel row to find the [source cells](manual/gondia_categories.csv).
The private originals contain identifiers. The extract retains serial, council
(column D) and category (F or H). The strings require legacy fonts. The
[decoder](../src/local_elections_maharashtra/build/gondia.py) handles only
reviewed forms. Category names are standardized glosses. Unrecognized or
compound categories remain blank in 21 rows. A zero indicates no women's
marker in a recognized category. It says nothing about a person's sex.

Only a unique Marathi match within the same block in the
[register](manual/rti_rosters/reservation_data.csv) gets an LBID.
The 665 exact matches cover 394 distinct IDs. The 226 unmatched readings
may contain decoding errors. Thirteen rows have no usable reading.
Recreate the extract with
`.venv/bin/python -m local_elections_maharashtra.collect.gondia /path/to/march12.xlsx /path/to/march13.xlsx`
in a checkout without the extract. Run `make checks` for the readable table.
Run `make catalog` to rebuild the annual tables from the public inputs.

The public schedule PDFs preserve page order and the fields transcribed.
They omit signatures and may cut off unrelated totals or continuation text.
Each schedule entry in [the fetch log](raw/fetch_log.csv) identifies the
private original by SHA-256. Rebuild the three image-only receipts with
`.venv/bin/python -m local_elections_maharashtra.collect.schedules JUNE_PDF AUGUST_PDF HINGOLI_PDF`
using the original scans and an empty destination.

## Hingoli district divisions

Use the elected-member return to enumerate district seats in each round.
Count categories separately in the reservation schedule. Both documents
describe the same office. A gap says what is missing in these copies.

| Round | Returned seats | Schedule rows read | Gaps |
|---|---:|---:|---|
| 2002 | [50](raw/rti/hingoli_2002_seats_redacted.pdf) | [47](raw/rti/hingoli_2002_reservations_tables.pdf) | Page 3 is blurred at divisions 7–9 |
| 2007 | [50](raw/rti/hingoli_2007_seats_redacted.pdf) | [49](raw/rti/hingoli_2007_reservations_tables.pdf) | Division 5 is absent between PDF pages 3 and 15 |
| 2012 | [50](raw/rti/hingoli_2012_seats_redacted.pdf) | [49](raw/rti/hingoli_2012_reservations_tables.pdf) | [Division 18](#hingoli-2012) |
| 2017 | [52](raw/rti/hingoli_2017_seats_redacted.pdf) | [52](raw/rti/hingoli_2017_reservations_tables.pdf) | Numbers complete, three names need review |

The year is the election round. The 2002 schedule was issued in 2001.
Use `zp_member_seats.parquet` and `zp_member_reservations.parquet` under each
year. Filter both on district. In 2017 the reservation table also includes
Thane and Kolhapur. Its catalog source is the common inventory. Each record identifies its
own public PDF by path and checksum. Within a document use the printed number
and one-based page and row. Count each newly numbered entry once. Ignore
village continuations. Do not carry numbers across elections.

### Before linking

On page 11 of the 2017 schedule, division 13 is नांदापुर (ST) and 14 is
येहळेगाव तु. (ST women). The return reverses those names on page 1.
Exclude both from automatic links. Division 34 also needs review. The
schedule on page 10 calls it असोला तर्फे लाख and lists जलालदाभा as village 8.
The latter is the heading in the return on page 2. The records retain each
source's numbers. A blank review note does not certify a geographic match.

The 2002 schedule on page 8 is faint. Excluding the three rows marked
`faint` leaves 44 readings. The [manual seat list](manual/hingoli_division_seats.csv)
leaves unclear names blank. The [manual category readings](manual/hingoli_division_reservations.csv)
use the [same codes as Thane](#thane-2017). GEN includes unreserved seats.
The readings are single transcriptions. The seat list checks the numbering,
but it does not independently verify the categories.

For 2002, 2007 and 2017, return page 1 corresponds to original page 2.
The public copy retains the division column. The schedule keeps every page
in PDF order, including the unreadable one. Page 16 of 2002 is rotated for
reading. Signature areas are omitted. Original hashes in the [fetch log](raw/fetch_log.csv)
link each public PDF to the [private source inventory](manual/rti_rosters/source_inventory.csv).
To reproduce these copies in a checkout without the outputs, run
`.venv/bin/python -m local_elections_maharashtra.collect.hingoli_divisions ORIGINAL_PDF ...`.
Run `make catalog` to build from the public receipts and transcriptions.

## Hingoli block seats

The [transcription](manual/hingoli_block_seats.csv) lists constituencies in the
Panchayat Samiti returns. These tables establish seats only. The division
numbers restart in each round and overlap the Zilla Parishad numbers. Include
year, district and tier in the key. Never assign a district category to a block
seat using its number.

| Year | Block seats | Original pages | Public columns |
|---|---:|---|---|
| 2002 | 100 | 6–13 | [Handwritten return](raw/rti/hingoli_2002_blocks_redacted.pdf) |
| 2007 | 100 | 5–9 | [Return](raw/rti/hingoli_2007_blocks_redacted.pdf) |
| 2012 | 100 | 7–12 | [Combined return](raw/rti/hingoli_2012_seats_redacted.pdf) |
| 2017 | 104 | 4–7 | [Return](raw/rti/hingoli_2017_blocks_redacted.pdf) |

The three separate block PDFs retain the serial, block and constituency
columns. Page and row numbers start at one and exclude headers from the row
count. Repeated marks in the block column carry down the printed block.
Seven 2002 names are left blank where the handwriting was unclear. Other
names are single manual readings and may contain spelling errors. Use the
PDF when identifying places. The 2007 and 2017 block counts are twice the
district counts in each block after accounting for the missing 2007 district
category. This checks assignment counts only.

To recreate the separate receipts from the same three private returns used
for the district tables, run
`.venv/bin/python -m local_elections_maharashtra.collect.hingoli_blocks ORIGINAL_PDF ...`
in a checkout without those outputs. Then run `make catalog`.

## Ratnagiri, Buldhana and Wardha

These are manual readings. Each row points to a public PDF page and a
one-based data row on that page. Count rows even when the name is masked.
Use district, year, office and source when matching numbers. Spelling in
faint scans is less reliable than serial order. No independent second
transcription has been made.

| District | Table | Year and rows | Reading and receipt |
|---|---|---|---|
| Ratnagiri | zp_member_seats | 1997 (58), 2002 (57), 2007 (57), 2012 (57), 2017 (55) | [CSV](manual/ratnagiri_zp_seats.csv) · [PDF](raw/rti/ratnagiri_zp_seats.pdf) |
| Buldhana | zp_member_reservations, block_member_reservations | 2017 (60 district, 104 block) | [CSV](manual/buldhana_2017.csv) · [PDF](raw/rti/buldhana_2017_reservations.pdf) |
| Wardha | gp_ward_reservations | 2015 (60), 2017 (88), 2018 (21), 2019 (424) | [CSV](manual/wardha_wards.csv) · [PDF](raw/rti/wardha_wards.pdf) |

Ratnagiri's elected-member notices establish which divisions appear in each
round. Division 1 changes from Rajapur block in 2002 to Mandangad in 2007.
Three division names remain blank (1997 numbers 3 and 41, 2017 number 43).
The public and original page numbers agree.

Buldhana's PDF starts on original page 29. Public page 5 switches from
district to block after row 4. Pages 10–11 jump from block 96 to 113.
The missing 16 numbers tell us about this copy only. Earlier notices
in the same file have yet to be transcribed.

Wardha's public PDF starts on original page 2. Its 68 head rows appear
only in the CSV so readers can count down to a ward entry. The 2015
notice includes Samudrapur as well as Hinganghat. Eight entries are
by-elections (`election_type=by`). Four rows explicitly say vacant
(`vacancy_explicit=1`). Zero means no such indication. Both fields
are null for Majalgaon. A row here represents a seat entry, so the
women's marker cannot measure elected women. Original page 6 row 3
has an unreadable category and women's marker. The March 2019 notice
skips council numbers 44–46. For येणोरा (32), original page 20 rows
20–21 have a blank ward cell between 1 and 3. Both entries remain,
with null ward number.

## Roster and register checks

The [Buldhana roster](manual/buldhana_gp_roster.csv) has 869 council serials
on [13 pages](raw/rti/buldhana_gp_roster.pdf) following the cover. Use
serial and page to look up the printed council name. The reservation
column is blank for 483 and 641. The suffix /W marks a women's seat.
The [workbook](manual/rti_rosters/reservation_data.csv) has 870 Buldana
rows with all four reservation periods blank. Block counts agree except
for Lonar (59 scan, 60 workbook). This does not identify the extra council.
Do not join on row order or use term expiry as an election date.

The [Dharur page comparison](manual/dharur_serials.csv) links 54 of 55
register pages to likely repeats in a longer scan using visual features
and page order. Short page 18 has no confident match. The [receipt](raw/rti/dharur_serials.pdf)
shows the serial strips from short pages 2–56, the summary on public
page 56 and a second view of short page 5 from long page 113 on public
page 57. The last serials sum to 511, matching the handwritten pairs
45+45, 4+7, 63+66 and 108+173. Agreement checks the aggregate only.
Neither companion CSV contributes rows to annual tables.

Run `make catalog` from a full checkout to rebuild the annual tables.
To recreate a receipt in a separate checkout with that output absent,
run `.venv/bin/python -m local_elections_maharashtra.collect.MODULE ORIGINAL_PDF`.
Use `ratnagiri`, `buldhana`, `hinganghat` or `buldhana_gp` respectively.
For `dharur` supply both PDFs, shorter first. The scripts check the
[original hashes](manual/rti_rosters/source_inventory.csv) and remove
personal columns. The [review](manual/rti_rosters/source_review.csv)
lists pages still requiring extraction. Originals remain private.
