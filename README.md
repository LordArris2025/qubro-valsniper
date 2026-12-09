# Qubro ValSniper

**AI-powered VALORANT Operator tendency and sniper profiler for pre-match coaching.**
Cloud9 x JetBrains: Sky's the Limit Hackathon 2026. Category 1 (VAL/GC), Operator Tendency & Sniper Profiler blueprint. Bonus track: Best AI-Powered Workflow Story.

> **Status: build in progress.** This repository starts as a documentation and evidence scaffold. Application code under `backend/` and `frontend/` is built inside JetBrains tools (PyCharm, JetBrains Air, Junie), and every build session is logged in [docs/evidence/EVIDENCE_LOG.md](docs/evidence/EVIDENCE_LOG.md). Nothing below is claimed as working until its row in the status table says VERIFIED.

| | |
|---|---|
| Demo video (YouTube, under 3 minutes) | PENDING |
| Working build for judges | Run from this repo (steps below). Hosted demo: PENDING |
| Methodology write-up | [docs/METHODOLOGY.md](docs/METHODOLOGY.md) |
| JetBrains usage and evidence | [AI_SHOWCASE.md](AI_SHOWCASE.md) and [docs/evidence/](docs/evidence/README.md) |
| One page for judges | [JUDGES.md](JUDGES.md) |
| Rule-to-evidence table | [COMPLIANCE.md](COMPLIANCE.md) |

## The problem

One Operator rifle (4,700 credits) decides map control, economy and early-round survival. Before a match, a coaching staff spends hours of VOD review to learn where the opposing sniper anchors, when they buy or save for the Operator, and how they react under utility pressure.

## What Qubro ValSniper does

It turns official GRID VALORANT match telemetry into a one-page sniper dossier per player and map:

- **Deterministic analytics first.** Python reads the GRID series files, builds round-level tables in DuckDB and computes five sniper metrics: Op Presence Rate, Opening Pick Index, Anchor Concentration, Utility Disruption Vulnerability and Re-Peek Aggression. Definitions: [docs/METRICS.md](docs/METRICS.md).
- **AI synthesis second.** A language model (Muse Spark 1.3 in the blueprint) receives only aggregated statistics plus evidence round IDs, and returns schema-validated JSON: tendency headline, hotspots, timing window, counter-utility plan, confidence. It cannot cite a round that was not in its input.
- **A coaching workbench.** Map minimap heatmap, side toggle, round evidence drill-down and an exportable briefing card.

Full design: [docs/BLUEPRINT.md](docs/BLUEPRINT.md) (the submitted proposal PDF is in [docs/proposal/](docs/proposal/)).

## Status

Status words: VERIFIED = checked in code or by a run recorded in the evidence log; PLANNED = designed, not built; PENDING = waiting on something outside the code.

| Area | Status |
|---|---|
| GRID dataset structure confirmed (positions, shots, flash/smoke events) | VERIFIED on a 20-series sample: positions yes (event snapshots, x/y only), shot events no, blind events no, flash/smoke cast data only ([docs/DATA_REPORT.md](docs/DATA_REPORT.md), [docs/DATA_VALIDATION.md](docs/DATA_VALIDATION.md)) |
| Ingestion (`.jsonl.zst` to DuckDB) | VERIFIED: 857 of 857 series loaded locally, 0 bad lines, 22 tests green. Known limits: retraction (`!`) events are skipped (15,712), stub games excluded via `meta/games.csv`, Operator ownership origin is inferred |
| Spatial transform and five metrics | VERIFIED: unit-square transform, 12 x 12 grid bins and OPR, OPI, Anchor Concentration, UDV, Re-Peek, each with hand-computed tests (42 tests green); run on real data for 3 players on 2 maps each; 3 rounds checked by hand against the raw feed. Caveats: Anchor Concentration is only a few points above the map baseline on real data ([docs/SPATIAL.md](docs/SPATIAL.md)), UDV is a cast-based estimate, OPR eligibility is an estimate |
| LLM layer with cache and offline fixtures | PARTIAL. VERIFIED: payload schema, grounding validator (including number-to-metric context), SQLite cache, provider chain, deterministic template (76 tests; 12 real dossiers built with no key and no network). VERIFIED live: 5 real Muse Spark calls on 2 cached dossiers (12 to 31 s each, answers passed the validator after 3 prompt iterations; one call was cut off by the token cap and one mislabelled a metric, both fixed). PLANNED: committed demo fixtures (licence decision pending) |
| FastAPI backend and React/Canvas workbench | PLANNED |
| Runs for a judge with no API key | PLANNED (design requirement) |

## Run it (final steps are written at the code freeze)

Target: a judge clones the repo, runs two commands and sees the full demo using committed fixtures, with no API key and no GRID download. The commands are filled in here when Phase 5 passes its smoke test.

```
# placeholder, replaced at freeze
git clone <this repo>
# make demo
```

Full GRID data is optional and is not redistributed here. See [data/README.md](data/README.md).

## Built with JetBrains

- **PyCharm Professional**: project, debugger for the spatial math, Database tools for the DuckDB tables, HTTP Client for the API, profiler for ingestion.
- **JetBrains Air**: coding agents (Claude) run as reviewed tasks; diffs are read before they are accepted.
- **Junie**: tests, refactors and review passes.

Configuration folders `.idea/`, `.junie/` and `.air/` are committed as supporting evidence (no secrets). What each tool did, with dated sessions, is in [AI_SHOWCASE.md](AI_SHOWCASE.md).

## Layout

```
backend/        Python 3.12 package, FastAPI app, tests (built in PyCharm/Junie/Air)
frontend/       React + Vite + Canvas 2D workbench
data/           README and a small sample (full GRID data is downloaded separately)
fixtures/       committed LLM response cache and demo fixtures
docs/           blueprint, metrics, data validation, build plan, build prompts, evidence
scripts/        evidence checker, commit-tag hook, report generator
```

## Licence and IP

AGPL-3.0, see [LICENSE](LICENSE). Third-party components: [THIRD_PARTY.md](THIRD_PARTY.md). Radar views are original minimal vector diagrams; no Riot Games artwork, logos or audio are used. Qubro ValSniper is an independent project and is not endorsed by or affiliated with Riot Games, Cloud9, GRID or JetBrains. VALORANT is a trademark of Riot Games, Inc.
