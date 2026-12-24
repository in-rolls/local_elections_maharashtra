PY = .venv/bin/python
RUFF = .venv/bin/ruff

.PHONY: sync admit collect data checks manifest readme lint test check

sync:
	uv sync --frozen --all-groups

# Local only: reads the depositor's original SEC downloads (not in this repository) and writes
# data/raw/, data/extracted/ and the logs. Usage:
#   make admit SOURCES='--source NAME=/path/to/folder --source NAME=/path/to/folder ...'
admit:
	$(PY) -m local_elections_maharashtra.collect.admit $(SOURCES)

# The files were downloaded by hand from the SEC portal; there is nothing to fetch.
collect:
	@echo "Sources were downloaded manually from the SEC portal; see data/README.md. Nothing to collect."

data: mumbai
	$(PY) -m local_elections_maharashtra.build.release
	$(PY) -m local_elections_maharashtra.build.gp_link_candidates
	$(PY) -m local_elections_maharashtra.build.rosters
	$(PY) -m local_elections_maharashtra.build.expiry
	$(PY) -m local_elections_maharashtra.build.history
	$(MAKE) catalog
	$(MAKE) checks readme manifest

.PHONY: catalog
catalog:
	$(PY) -m local_elections_maharashtra.build.catalog

checks:
	$(PY) -m local_elections_maharashtra.build.loha
	$(PY) -m local_elections_maharashtra.build.gondia
	$(PY) -m local_elections_maharashtra.collect.council_reports --inventory-only
	$(PY) -m local_elections_maharashtra.build.checks

manifest:
	$(PY) -m local_elections_maharashtra.build.manifest write

readme:
	$(PY) -m local_elections_maharashtra.build.readme
	$(PY) -m local_elections_maharashtra.build.readme_rosters

lint:
	$(RUFF) check .

test:
	$(PY) -m pytest -q

check: lint test mumbai-check
	$(PY) -m local_elections_maharashtra.build.manifest verify

.PHONY: mumbai mumbai-check mumbai-harvest mumbai-boundaries
mumbai:
	$(PY) -m local_elections_maharashtra.mumbai.parse
	$(PY) -m local_elections_maharashtra.mumbai.transitions
	$(PY) -m local_elections_maharashtra.mumbai.ward_crosswalk

mumbai-check:
	$(PY) -m local_elections_maharashtra.mumbai.validate

mumbai-harvest:
	$(PY) -m local_elections_maharashtra.mumbai.harvest

mumbai-boundaries:
	$(PY) -m local_elections_maharashtra.mumbai.boundaries

.PHONY: year-first
OUT ?= dist/year-first
year-first:
	python3 -m local_elections.tools.export_state_catalog "$(OUT)" .
