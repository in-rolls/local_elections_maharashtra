# Working on this data repository

This is a point-in-time data collection. Follow the [data-repository policy](https://github.com/soodoku/data-repos#maintenance-policy).

- Preserve sources, collection dates, provenance, schemas and reproducible parsing commands. Every committed source file is listed in `data/raw/fetch_log.csv` or `data/extracted/sarpanch_extracts.csv` with its sha256; never overwrite one.
- `make data` rebuilds every release table offline from `data/raw/`, `data/extracted/` and `data/manual/`. Run `make check` once when code, inputs or outputs change.
- `make admit` reads the original SEC downloads, which are not in this repository, and only the depositor can run it.
- For the rural SEC collection, only sarpanch rows are deposited. Municipal ward records and their original documents belong under data/maharashtra/. Never commit a file that also holds ward-member rows; commit its sarpanch-row extract instead.
- Every value that differs from its source cell keeps the printed value in a `*_raw` column and is counted in `data/checks/changes.csv`.
- Do not add blanket CI, recurring dependency checks, version matrices, Docker/VM checks, pre-commit, Preen or package-release scaffolding.
- Ask when source meaning is unclear. Never infer substantive data values to make a check pass; never infer a person's sex from a name.

## Year-first election catalog

Keep state sources, local office names and parsing here. Use the
[national definitions](https://github.com/in-rolls/local_elections/blob/b69ad6a1dbf544e07b9218cacbc6be50b1db4e31/docs/state_repositories.md)
for `body_type`, `tier` and `record_type` in `data/release/catalog.csv`.
Check the institution a local office belongs to before mapping its name.
Propose new codes and rejection tests in the national repository first.

Run `make year-first` with the national `src` on PYTHONPATH, PyArrow 23.0.1
and a fresh output directory. The Election catalog workflow runs the national
validator pinned in `.github/workflows/election-catalog.yml` on release changes.
Inspect changed source rows before updating checksums. A passing check
cannot establish that a valid office code was assigned to the right contest.

Final exports use `YYYY/<office>_<plural_record_type>.parquet`. Preserve
the source filenames. Include state, body_type, tier and record_type on
each row and year for dated tables. Review national drift warnings before
updating the validator and the definitions link together.

## RTI election sources

For new RTI reservation series, keep the original and ship the notification with the table
and record its checksum, page and printed identifier on each row. Keep personal
contact details out of public copies and extracted tables. Verify each redaction against the original and retain both checksums. The original rural SEC portal admission
rule continues to apply to its own member reports. Keep proposals distinct from
final draws and distinguish reservation categories from winner characteristics.
