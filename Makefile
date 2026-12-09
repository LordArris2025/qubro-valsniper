# Qubro ValSniper. Needs Python 3.12+ and Node 20+ (Node only to build the UI).
PY := .venv/bin/python
PORT ?= 8000

.PHONY: setup test build demo live ingest fixtures clean

setup:  ## create the venv, install the backend and the UI dependencies
	python3 -m venv .venv
	$(PY) -m pip install -q -e ".[dev]"
	cd frontend && npm ci

test:  ## backend tests, lint, UI unit tests and the offline smoke test
	$(PY) -m pytest -q
	.venv/bin/ruff check backend
	cd frontend && npm test && npm run build && npx playwright test

build:  ## build the UI into frontend/dist (served by the API)
	cd frontend && npm run build

demo: build  ## offline demo: committed fixtures, no GRID data, no network, no API key
	@echo "Open http://127.0.0.1:$(PORT)"
	env -u MUSE_API_KEY VALSNIPER_MODE=fixtures $(PY) -m uvicorn --factory valsniper.api.main:build_app --port $(PORT)

live: build  ## live mode: needs data/valsniper.duckdb (see `make ingest`); uses MUSE_API_KEY if set
	@echo "Open http://127.0.0.1:$(PORT)"
	$(PY) -m uvicorn --factory valsniper.api.main:build_app --port $(PORT)

ingest:  ## build the local database from data/grid (about 30 minutes for all 857 series)
	$(PY) -m valsniper.ingest --data data/grid --db data/valsniper.duckdb --resume

fixtures:  ## rebuild the committed demo fixture from the local database
	$(PY) scripts/build_fixture_cache.py --fresh

clean:
	rm -rf frontend/dist frontend/test-results
