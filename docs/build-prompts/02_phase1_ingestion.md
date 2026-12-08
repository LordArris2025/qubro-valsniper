# Phase 1: ingestion (builder)

```
Context: read .junie/guidelines.md, docs/BLUEPRINT.md, docs/DATA_REPORT.md (real schema), docs/ARCHITECTURE.md.

Task: implement backend/src/valsniper/ingest/ :
- schema.py: Pydantic v2 models that match the REAL schema in docs/DATA_REPORT.md (no invented fields; unknown extra fields tolerated).
- parser.py: streaming reader for .jsonl.zst (zstandard + orjson), yielding validated events; bad lines are counted and logged, not fatal.
- loader.py: writes DuckDB tables: series, games, rounds, players, events, shots (if present), utility (if present). Include Operator ownership tracking per round (bought, carried over, picked up, dropped).
- cli.py: `python -m valsniper.ingest --data data/grid --db data/valsniper.duckdb [--limit N]` with progress logging and a summary.
- scripts/make_synthetic_series.py: generate a tiny synthetic series in the same shape as the real files, with hand-known Operator rounds, for tests and for data/sample/.

Tests (backend/tests/test_ingest.py): parse the synthetic series, assert exact row counts and Operator-round count; assert corrupted lines are skipped and counted.

Acceptance: pytest green; ingesting N real series produces tables with plausible counts; a summary is printed. Commit with a tool tag.
```

PyCharm part for evidence: open the DuckDB file in the Database tool, screenshot the tables; profile the ingestion of ~20 series with the PyCharm profiler and note the time.
