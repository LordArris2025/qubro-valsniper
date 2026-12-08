# Project guidelines: Qubro ValSniper

Goal: a VALORANT Operator (sniper) tendency profiler for pre-match coaching, built for the Cloud9 x JetBrains hackathon (Category 1). Read `docs/BLUEPRINT.md` first.

## Stack
- Backend: Python 3.12, zstandard, orjson, Pydantic v2, DuckDB, NumPy, SciPy, Shapely, scikit-learn (DBSCAN), FastAPI, pytest, ruff.
- Frontend: React + Vite + TypeScript, Canvas 2D minimap.
- LLM layer: provider interface with Muse Spark 1.3 client, SQLite response cache and committed fixtures. The app must run fully with no API key.

## Rules that must not be broken
1. **No invented data fields.** Parse only what exists in the real GRID files. Unknowns go to `docs/DATA_REPORT.md`, and the affected metric definition in `docs/METRICS.md` is changed to match reality.
2. **Grounding.** The LLM receives aggregated statistics and evidence IDs (`series_id`, `game_number`, `round_number`) only. Validate its JSON output against a Pydantic schema and reject any cited ID that was not in the input.
3. **Deterministic core.** All numbers shown in the UI come from Python/DuckDB, never from the LLM.
4. **Offline demo.** `make demo` (or the documented equivalent) must work with committed fixtures, no network, no API key, no full GRID data.
5. **No secrets.** Keys come from environment variables. `.env` is ignored. Never print keys.
6. **No raw GRID data in git.** Only small, clearly allowed samples or synthetic fixtures. See `data/README.md`.
7. **IP.** Original minimal vector radar diagrams and icons. No Riot Games artwork, logos, audio or map images.
8. **Tests.** Every metric has a unit test with a hand-computed expected value. Run `pytest` before every commit.
9. **Small commits** with a tool tag: `[JB:Junie]`, `[JB:Air]`, `[JB:PyCharm]` or `[Manual]`. Example: `[JB:Air] ingestion: stream .jsonl.zst into round tables`.
10. **Evidence.** After each session, add a row to `docs/evidence/EVIDENCE_LOG.md` (date, tool, model, task, what changed, screenshot path).

## Code style
- Type hints everywhere, `ruff` clean, small pure functions for metrics, no global state.
- Public functions have a one-line docstring stating the metric definition they implement and the `docs/METRICS.md` section.
- Frontend: function components, no UI library needed, accessible contrast, works at 1366x768.

## Phase order
Phase 0 data discovery, 1 ingestion, 2 spatial and metrics, 3 LLM layer, 4 API and UI, 5 polish and submission. Prompts are in `docs/build-prompts/`.
