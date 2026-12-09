# Architecture (design, not yet built)

This is the intended design. Sections get a "Built" note with a commit hash as each part lands.

```
GRID files (.jsonl.zst)
   |  Phase 1: streaming parser (zstandard + orjson + Pydantic)
   v
DuckDB tables: series, games, players, rounds, round_players, kills, damage, ability_events, casts, operator_rounds (no shots table: GRID has no shot events)
   [Built, Phase 1: ingest/schema.py, parser.py, extract.py, loader.py, cli.py]
   |  Phase 2: SQL + NumPy feature engine, coordinate transformer, clustering
   v
Per player/map/side feature dossier  (numbers + evidence round IDs)
   |  Phase 3: provider interface
   |     MuseSparkProvider  -> live API
   |     CacheProvider      -> SQLite keyed (player_id, map_name, dataset_hash)
   |     TemplateProvider   -> deterministic text from metrics (no network)
   v
Schema-validated coaching JSON (rejects citations not in the input)
   |  Phase 4: FastAPI   [Built: backend/src/valsniper/api, offline fixtures in fixtures/llm_cache/demo.sqlite]
   v
React + Canvas 2D workbench   [Built: frontend/]: heatmap, sightlines, round drill-down, briefing card
```

## Key design decisions
- **Deterministic first.** The UI never displays a number that came from an LLM.
- **Grounded citations.** The validator rejects any `(series_id, game_number, round_number)` not present in the request payload.
- **Offline path.** Provider order: cache, then live (if key present), then template. A judge with nothing configured still sees a full dossier.
- **Minimap.** Original minimal vector outline per map, produced from the data's own coordinate extents plus hand-tuned simple shapes. No Riot imagery.
- **Config.** Environment variables only (`MUSE_API_KEY`, `VALSNIPER_DATA_DIR`). `.env.example` is committed, `.env` is not.

## Planned module layout
```
backend/src/valsniper/
  ingest/      parser.py, schema.py, loader.py, cli.py
  spatial/     transform.py, clustering.py
  metrics/     opr.py, opi.py, anchor.py, udv.py, repeek.py
  llm/         provider.py, muse_spark.py, cache.py, template.py, schema.py, prompts.py
  api/         app.py, routes.py
backend/tests/
frontend/src/  components/, canvas/, api/
```
