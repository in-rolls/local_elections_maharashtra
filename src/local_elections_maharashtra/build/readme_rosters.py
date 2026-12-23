"""Write the roster section of data/README.md and the roster block of README.md from the roster
release and its ledgers, so that no number in either file is typed by hand. Each sits between the
markers below; build/readme.py writes the rest of data/README.md and keeps this section."""

import pandas as pd

from local_elections_maharashtra.paths import CHECKS, DATA, MANUAL, RELEASE, ROOT

START, END = "<!-- rosters:start -->", "<!-- rosters:end -->"

CHECK_TEXT = {
    "workbook_only": "Priyadarshi Amar’s workbook, no page-level verification claimed",
    "two_readings": "two independent readings of the scan agree",
    "reading_agrees_workbook": "one reading of the scan agrees with the typed workbook",
    "corrected": "the typed value was corrected from the document (see `correction_reason`, `correction_source`)",
    "reading_and_sec": "one reading of the scan agrees with the SEC's published reservation",
    "page_viewed": "readings settled by viewing the page",
    "one_reading_degraded_page": "typed value kept; one reading on a degraded page agrees, no second reading",
    "not_read": "typed value kept; no reading covers this cell",
    "document_prints_no_category": "the document prints no category for this round",
    "unsettled": "released without a value: the readings or the documents disagree",
}
STRATA = {"corrected": "corrected values", "handwritten": "handwritten pages", "reading_agrees_workbook": "one reading agreeing with the workbook",
          "reading_only": "values from the readings only", "sec_or_page": "SEC-backed or page-viewed", "two_readings": "two readings"}
COLUMNS = {
    "lbid": "Local body ID from the workbook snapshot, null without a unique link. Join to the coverage table using lbid and roster_year.",
    "district, block, gram_panchayat": "District, taluka and GP, whitespace tidied; typed values in the `*_raw` columns. For GPs not in the workbook, the name as the document prints it (Devanagari, `script` = `devanagari`)",
    "gram_panchayat_devanagari": "The GP's Devanagari name, from the workbook or the document",
    "tier, tier_local": "`gp_head`, `sarpanch`",
    "roster_year": "The reservation round as a year: 1995, 2000, 2005, 2010, 2015, 2020. No election year is assigned",
    "workbook_column, roster_year_basis": "The workbook column the value was typed in (null for values from the readings only); `workbook_column` or `document`",
    "round_scope": "`partial` where the document lists only some categories for the round (values only for the GPs it lists), `unknown` for workbook-only entries, otherwise `all`",
    "reserved_raw": "The value as typed in the workbook (after any correction), or as read from the document",
    "reserved_caste_local, reserved_caste": "`GEN`, `BCC`, `SC`, `ST`; pooled `NONE`, `BC`, `SC`, `ST`. A property of the seat",
    "reserved_woman": "1 women's seat, 0 not; null where the document gives the caste category only",
    "reserved_label, reserved_caste_scheme": "Pooled label (e.g. `SC Woman`); `sc_st_obc`",
    "workbook_value_raw": "The value the research assistants typed, before any correction",
    "transcription_corrected, correction_reason, correction_source": "Whether the typed value was corrected; why; the document and page",
    "document_check, document_check_detail": "How the released value was checked against the RTI document (see *How each value was checked*)",
    "workbook_remarks": "The research assistants' remark on the row, if any",
    "transcription": "`priyadarshi_workbook` (additional entries), `workbook_2023` (typed by research assistants) or `rti_reading_2026` (from the scan readings only)",
    "source_path, source_row_number, source_sha256, original_row_number": "The committed file and row the value comes from; its hash; the row in the original workbook",
    "rti_documents, rti_document_kind, provenance_level": "The RTI replies for this taluka (see `manual/rti_rosters/documents.csv`); their kind; `document` or `workbook`",
    "sec_check, sec_event_id": "For workbook additions only, comparison status and the matching SEC seat_event_id. See coverage below.",
}


def n(x):
    return f"{int(x):,}"


def table(rows, head):
    out = ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
    out += ["| " + " | ".join(str(c) for c in r) + " |" for r in rows]
    return "\n".join(out)


def splice(path, block):
    """Replace the marked block of `path` with `block`, which carries the markers."""
    text = path.read_text()
    start, end = text.index(START), text.index(END) + len(END)
    path.write_text(text[:start] + block + text[end:])


def render():
    r = pd.read_parquet(RELEASE / "sarpanch_rti_reservations.parquet")
    changes = pd.read_csv(CHECKS / "roster_changes.csv")
    spot = pd.read_csv(CHECKS / "roster_spot_check.csv", dtype=str, keep_default_na=False)
    unsettled = pd.read_csv(CHECKS / "roster_unsettled.csv", dtype=str, keep_default_na=False)
    cells = pd.read_csv(MANUAL / "rti_rosters" / "settled_cells.csv", dtype=str, keep_default_na=False)
    withheld = pd.read_csv(MANUAL / "rti_rosters" / "withheld_workbook_rows.csv", dtype=str)
    wb = pd.read_csv(MANUAL / "rti_rosters" / "workbook_rows.csv", dtype=str, keep_default_na=False)

    frame = pd.read_parquet(CHECKS / "sarpanch_coverage.parquet")
    added = r[r["provenance_level"] == "workbook"]
    counts = added["sec_check"].value_counts()
    exclusions = pd.read_csv(CHECKS / "roster_exclusions.csv")
    gps = r.groupby(["district", "block", "gram_panchayat"]).ngroups
    by_round = r.groupby("roster_year").agg(rows=("gram_panchayat", "size"), valued=("reserved_caste", lambda s: s.notna().sum()))
    by_district = r.groupby("district").agg(talukas=("block", "nunique"), gps=("gram_panchayat", "nunique"), rows=("gram_panchayat", "size"),
                                            first=("roster_year", "min"), last=("roster_year", "max"))
    by_district["gps"] = r.drop_duplicates(["district","block","gram_panchayat"]).groupby("district").size()
    checks = r["document_check"].value_counts()
    corrected = int(r["transcription_corrected"].fillna(False).sum())
    from_readings = int((r["transcription"] == "rti_reading_2026").sum())
    women_unknown = int((r["reserved_woman"].isna() & r["reserved_caste"].notna()).sum())
    partial = int((r["round_scope"] == "partial").sum())
    n_spot = len(spot)
    disagree = int(spot["verdict"].str.startswith("disagree").sum())
    caste_only = int((spot["verdict"] == "agree_caste_only").sum())
    bound = 1 - 0.05 ** (1 / n_spot) if disagree == 0 else None
    strata = spot.groupby("stratum").size()
    # agreement with SEC published reservations, where both exist (2015 and 2020 rounds)
    sec = cells[(cells["sec_value"] != "") & (cells["workbook_row"] != "")][["workbook_row", "roster_year", "sec_value"]]
    rr = r[(r["provenance_level"] == "document") & r["source_row_number"].notna() & r["reserved_caste_local"].notna() & r["reserved_woman"].notna()].copy()
    rr["code"] = rr["reserved_caste_local"] + rr["reserved_woman"].map({1: "(W)", 0: ""})
    rr["k"] = rr["source_row_number"].astype(int).astype(str) + "|" + rr["roster_year"].astype(str)
    sec["k"] = sec["workbook_row"] + "|" + sec["roster_year"]
    mm = sec.merge(rr[["k", "code"]], on="k")
    sec_agree, sec_n = int((mm["code"] == mm["sec_value"]).sum()), len(mm)
    n_unsettled = len(unsettled)

    status = f"""{START}

| | |
|---|---:|
| GP-rounds (`sarpanch_rti_reservations`) | {n(len(r))} |
| Distinct GP names within blocks / talukas / districts | {n(gps)} / {r.groupby(['district', 'block']).ngroups} / {r['district'].nunique()} |
| Rounds | {', '.join(str(y) for y in by_round.index)} |
| Workbook-only rows | {n(len(added))} |
| Values checked against the scans | {n(len(r) - len(added) - checks.get('not_read', 0) - checks.get('document_prints_no_category', 0))} |
| Typed values corrected from the documents | {n(corrected)} |
| Values from the scan readings only (1995 and 2000 rounds, blank cells, GPs not typed) | {n(from_readings)} |
| Blind check of {n_spot} document-backed cells | {n_spot - disagree} agree, {disagree} disagree |

{END}"""
    splice(ROOT / "README.md", status)

    t2 = changes[changes["rule_id"] == "T2"]
    doc = f"""{START}

## RTI sarpanch reservation rosters

`release/sarpanch_rti_reservations.parquet`: one row per gram panchayat (GP) per reservation round,
giving the category the sarpanch seat was reserved for. {n(len(r))} rows, {n(gps)} GPs in
{r.groupby(['district', 'block']).ngroups} talukas of {r['district'].nunique()} districts, rounds 1995 to 2020. GP counts use distinct district, block and GP name combinations.
The same GP can have multiple spellings or scripts. Use `sarpanch_results` for the
reservation at election time. The roster describes rounds and can overlap election records.

### Coverage and workbook additions

[Priyadarshi Amar’s workbook extract](manual/rti_rosters/reservation_data.csv) supplies
{n(len(added))} additional rows. `original_row_number` starts at 1 after the header.
The extract retains the original period columns, geography, local body ID and expiry year.
The original admission log (`search_log/roster_rows_not_admitted.csv`) describes the
earlier document subset. Some entries came from result notifications. Workbook provenance
does not identify a particular notification or page. The workbook's 2021-25 column
maps to round 2020. [Exclusions](checks/roster_exclusions.csv) retain {n(len(exclusions))}
nonblank cells with missing geography or uninterpretable category.

[Coverage](checks/sarpanch_coverage.parquet) crosses {n(frame.lbid.nunique())} distinct nonblank
workbook IDs with six rounds. The key is `lbid` and `roster_year`. Join on both after dropping null IDs from the roster. The workbook has
{n(len(pd.read_csv(MANUAL / 'rti_rosters/reservation_data.csv')) - frame.lbid.nunique())} rows without IDs.
Geography and `expiry_year` describe the workbook snapshot. They do not establish
historical boundaries or the population eligible in any round. Do not divide the
number of observations by the snapshot size to estimate historical coverage.

{table([[y, n(x.roster_source.count()), n(x.seat_event_id.count()) if y >= 2015 else "outside window", n(x.existence_evidence.eq("unknown").sum())] for y,x in frame.groupby("roster_year")], ["Round", "Roster rows linked", "Direct contests linked", "Neither linked"])}

`roster_source` gives the provenance of the entry at that workbook row and round.
For document-only entries without a workbook row we require a unique Marathi name
within district and block. {n(len(r)-frame.roster_source.count())} roster rows lack an ID link.
`roster_category_known` requires a recorded category. `existence_evidence` is observed
if either source links, otherwise unknown. `selection_method` is direct for linked SEC
contests and unknown otherwise. Missing links cannot identify indirect elections.

`sec_match` requires a unique district, block and English GP name in the workbook and
one general election in 2017–19 for round 2015 or 2021–24 for round 2020. We fold case
and whitespace. Exclude by-elections and the ambiguous 2020 boundary. Status is
`matched`, `ambiguous`, `no_match` or `outside_window`. Join `seat_event_id` to
`sarpanch_results` for the reported election year and reservation.

Among the additions, `sec_check` records {n(counts.get("agree",0))} agreements and
{n(counts.get("disagree",0))} disagreements on category and women's reservation.
Other codes are `outside_sec_years`, `ambiguous`, `no_match` and `incomplete_sec`.
Retain both values when they differ. The scan checks below apply only to the original
document subset.

{table([[d, n(x.talukas), n(x.gps), n(x.rows), f"{x.first}-{x.last}"] for d, x in by_district.iterrows()], ['District', 'Talukas', 'GPs', 'GP-rounds', 'Rounds'])}

{table([[y, n(x.rows), n(x.valued)] for y, x in by_round.iterrows()], ['Round', 'GP-rounds', 'With a category'])}

### Sources

The RTI replies are scanned PDFs and photos: printed rosters (one row per GP, one column per
round), category lists, draw orders and draw minutes, and handwritten registers. They are
listed in [`manual/rti_rosters/documents.csv`](manual/rti_rosters/documents.csv) with their size and
sha256. The scans are not in this repository: several name private people (RTI applicants,
attendees at the draws, the children who drew the chits, phone numbers).

### How the data were made

1. **Typed workbook.** Research assistants read the RTI replies and typed the reservations into a
   workbook whose rows come from the SEC's list of GPs and term-expiry dates
   ([`manual/rti_rosters/workbook_rows.csv`](manual/rti_rosters/workbook_rows.csv), {n(len(wb))} rows used here). It has four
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

{table([[f'`{k}`', CHECK_TEXT.get(k, k), n(v)] for k, v in checks.items()], ['`document_check`', 'Meaning', 'Rows'])}

### Blind check

A random sample of {n_spot} document-subset cells (seed 20261114), stratified by how each value was
checked ({', '.join(f'{STRATA.get(k, k)} {v}' for k, v in strata.items())}), was read again from the scans by fresh AI
readers who saw no released, typed or earlier values. {n_spot - disagree - caste_only} agree in full; {caste_only} agree on
the caste category where the pages shown carry no women's draw; {disagree} disagree.""" + (
        f" With no error in {n_spot} cells, the error rate is below {bound:.1%} at 95% confidence." if bound else "") + f"""
The sample and every answer are in [`checks/roster_spot_check.csv`](checks/roster_spot_check.csv). The check was made by AI
readers, not by a person.

Within the document subset, where the SEC's published reservation for the 2017-2024 elections can be matched to a GP and
round, the released value agrees with it in {n(sec_agree)} of {n(sec_n)} cells.

### Columns

{len(r.columns)} columns.

{table([[', '.join(f'`{x.strip()}`' for x in k.split(',')), v] for k, v in COLUMNS.items()], ['Column', 'Meaning'])}

### What was changed from the sources

Every rule is counted in [`checks/roster_changes.csv`](checks/roster_changes.csv); typed spellings and how each is read
are in [`checks/roster_vocabulary.csv`](checks/roster_vocabulary.csv).

- {n(corrected)} typed values are corrected from the documents, in {len(t2)} groups
  ([`manual/corrections.csv`](manual/corrections.csv): old value, new value, reason, document and page). The typed
  value stays in `workbook_value_raw`.
- {n(from_readings)} values come from the readings only (rule T5).
- {len(withheld)} workbook rows are withheld because they duplicate another row
  ([`manual/rti_rosters/withheld_workbook_rows.csv`](manual/rti_rosters/withheld_workbook_rows.csv)).
- {n(checks.get('unsettled', 0))} typed values are released without a category because the readings or the documents
  disagree with them, and {n(n_unsettled - checks.get('unsettled', 0))} further GP-rounds from the readings are not released
  ([`checks/roster_unsettled.csv`](checks/roster_unsettled.csv)).

### Known issues

- Readings and the blind check were made by AI models. The corrections record this in their
  `reviewer` field.
- {n(women_unknown)} values give the caste category without the women's reservation (`reserved_woman` null): lists that
  name the caste only, and Panvel's 2010-15 table, which prints no women's marks.
- {n(partial)} values come from rounds the document lists only in part (`round_scope` = `partial`); GPs the
  list does not name have no row for that round.
- Tala, 2010-15: the 4 November 2011 re-draw lists five GPs as women's seats, while the 2020 minutes
  say two of them held no women's seat in 2010-15 or 2015-20. Whether the re-draw took effect is
  not settled; the five cells are released without a category. The 2011 re-draws of Dharmabad and
  Parbhani are released as final; no document here contradicts them.
- {n(checks.get('not_read', 0))} typed values have no reading behind them (`not_read`): the RTI pages for those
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

{END}"""
    splice(DATA / "README.md", doc)
    print("wrote the data/README.md roster section and the README.md roster block")


if __name__ == "__main__":
    render()
