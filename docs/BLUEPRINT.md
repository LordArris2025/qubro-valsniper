# Engineering blueprint: Qubro ValSniper

Markdown version of the submitted proposal (`docs/proposal/Qubro_ValSniper_Proposal.pdf`) so coding agents can read it. Section 8 lists the revisions made after the proposal was written; where they disagree, **section 8 wins**.

Target: Category 1 (VAL/GC), Operator Tendency & Sniper Profiler. Bonus track: Best AI-Powered Workflow Story (`AI_SHOWCASE.md`). Data: official GRID VALORANT dataset (857 series). Deadline: 12 Jan 2027, 11:00 PT (13 Jan 2027, 03:00 MYT). Licence: AGPL-3.0.

## 1. Objective
A single Operator rifle (4,700 credits) dictates map control, economy swings and early-round survival. Coaching staffs spend hours on VOD review to learn where an opposing sniper anchors, when they force-buy or save for the Operator, and how they react to utility pressure. Qubro ValSniper converts GRID telemetry into a pre-match sniper dossier: map-specific heatmaps, opening-duel metrics and counter-play protocols. Scope is deliberately narrow (Operator only) to reduce risk and add depth.

## 2. Architecture (four tiers, local-first)

| Layer | Stack | Responsibility |
|---|---|---|
| 1. Telemetry ingestion and normalisation | Python 3.12, zstandard, orjson, Pydantic v2, DuckDB/Parquet | Stream `.jsonl.zst` from `val/` and `val-ability-supplements/`; filter Operator purchase, equip, kill, death, damage, position events into round-level tables |
| 2. Spatial and tactical feature engine | NumPy, SciPy, Shapely, custom coordinate transformer | Map world X/Y/Z to a normalised 2D minimap per map; angle hold, peek velocity, first-duel timing, trade proximity, economy tags |
| 3. AI analytical layer | Muse Spark 1.3 API, structured JSON | Consume aggregated player-map profiles (never raw logs); output tendencies, risk-reward, rotation triggers, utility counter-play |
| 4. Coaching workbench UI | FastAPI, React, Vite, Canvas 2D | Team/player selectors, side toggle, angle clusters, round timeline, exportable briefing cards |

## 3. Flow
GRID files, then (1) streaming decompression and schema validation in a parser worker, then (2) DuckDB feature engineering and spatial clustering (DBSCAN or grid bins), then (3) grounded context packaging (compact JSON dossier plus evidence round IDs), then (4) LLM tactical synthesis (schema-validated JSON), then (5) web UI: minimap heatmap, sightline overlay, round evidence drill-down.

## 4. Specifications
### 4.1 Extraction rules
- **Operator detection:** track weapon state where `weapon_id`/`weapon_name` is Operator, including picked-up or carried Operators across survived rounds.
- **Round context:** tag each Operator round with side, team loadout tier (`full_buy`, `semi_buy`, `hero_op`), round outcome and spike plant status.
- **Spatial normalisation:** per-map affine transform (`scale_x`, `scale_y`, `offset_x`, `offset_y`) from world coordinates to our own minimal radar diagram.

### 4.2 Metrics
Precise definitions are in `docs/METRICS.md` (authoritative). Proposal summary: Op Presence Rate, Opening Pick Index, Anchor Concentration, Utility Disruption Vulnerability, Re-Peek Aggression Score.

### 4.3 LLM protocol
- Zero-hallucination grounding: every recommendation cites exact `series_id`, `game_number`, `round_number` keys from the input payload.
- Output contract: `tendency_headline`, `map_hotspots[]`, `timing_window_sec`, `counter_utility_plan`, `confidence_level`. High confidence at n >= 15 Operator rounds.
- Fallback cache: SQLite/JSON keyed by `(player_id, map_name, dataset_hash)` so playback is instant and resilient.

## 5. Agent division of work
Phases 1 to 5 are split between a deep-reasoning agent (schema design, spatial math, prompt architecture, audit) and a high-throughput builder agent (ingestion CLI, metric calculators, API client, UI, tests, docs). All of it runs inside JetBrains Air/Junie in PyCharm so the work is evidenced. Concrete prompts: `docs/build-prompts/`.

## 6. Governance
AGPL-3.0 `LICENSE` at root; `.idea/`, `.junie/`, `.air/` committed without secrets; original radar diagrams and icons only; `AI_SHOWCASE.md` maintained during the build.

## 7. Timeline
14-day core build, then buffer for the video and repo audit. See `docs/BUILD_PLAN.md` for the dated plan.

## 8. Revisions after proposal (authoritative)
1. **Data first.** Phase 0 confirms the real GRID schema (player positions, shot events, flash/smoke events and their time resolution) before any metric is coded. Metrics are redefined to match reality, with a fallback for each.
2. **OPI denominator fixed.** See `docs/METRICS.md`.
3. **Offline by design.** The app runs for a judge with no API key and no full GRID download, using committed fixtures and the LLM response cache.
4. **Provider interface.** The LLM client sits behind an interface; Muse Spark 1.3 is the primary provider, cached responses and a deterministic template generator are the fallbacks.
5. **Build tool wording.** Build agents are used through JetBrains Air/Junie inside PyCharm, not outside it.
6. **Submission checklist.** Add the methodology write-up (`docs/METHODOLOGY.md`) and judge run instructions (README) to the deliverables.
7. **Scope order of sacrifice.** If time runs short, DBSCAN is replaced by grid bins first; the UI is never cut.
