<p align="center"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/brand/logo-lockup.png"><img src="docs/brand/logo-lockup-light.png" alt="Qubro ValSniper" width="520"></picture></p>

# Qubro ValSniper

**AI-powered VALORANT Operator tendency and sniper profiler for pre-match coaching.**
Cloud9 x JetBrains: Sky's the Limit Hackathon 2026. Category 1 (VAL/GC), Operator Tendency & Sniper Profiler blueprint. Bonus track: Best AI-Powered Workflow Story.

> **Status (2026-12-12): the application runs and is tested; the demo video is linked below.** The backend, the AI layer and the workbench exist and are tested (see the table below). There is no hosted demo. Application code under `backend/` and `frontend/` is built inside JetBrains tools (PyCharm, JetBrains Air and, for one task, Junie; see "Built with JetBrains"), and every build session is logged in [docs/evidence/EVIDENCE_LOG.md](docs/evidence/EVIDENCE_LOG.md). Nothing below is claimed as working until its row in the status table says VERIFIED.

| | |
|---|---|
| Demo video (YouTube, under 3 minutes) | https://youtu.be/yizaOT_wA8A |
| Working build for judges | Run from this repo (steps below). No hosted demo: the offline demo runs from the committed fixtures with no key and no network. |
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

Status words: VERIFIED = checked in code or by a run recorded in the evidence log; PLANNED = designed, not built.

| Area | Status |
|---|---|
| GRID dataset structure confirmed (positions, shots, flash/smoke events) | VERIFIED on a 20-series sample: positions yes (event snapshots, x/y only), shot events no, blind events no, flash/smoke cast data only ([docs/DATA_REPORT.md](docs/DATA_REPORT.md), [docs/DATA_VALIDATION.md](docs/DATA_VALIDATION.md)) |
| Ingestion (`.jsonl.zst` to DuckDB) | VERIFIED: 857 of 857 series loaded locally, 0 bad lines, 22 tests green. Known limits: retraction (`!`) events are skipped (15,712), stub games excluded via `meta/games.csv`, Operator ownership origin is inferred |
| Spatial transform and five metrics | VERIFIED: unit-square transform, 12 x 12 grid bins and OPR, OPI, Anchor Concentration, UDV, Re-Peek, each with hand-computed tests (42 tests green); run on real data for 3 players on 2 maps each; 3 rounds checked by hand against the raw feed. Caveats: Anchor Concentration is only a few points above the map baseline on real data ([docs/SPATIAL.md](docs/SPATIAL.md)), UDV is a cast-based estimate, OPR eligibility is an estimate |
| LLM layer with cache and offline fixtures | VERIFIED: payload schema, grounding validator (including number-to-metric context), SQLite cache, provider chain, deterministic template; 5 real Muse Spark calls passed the validator after 3 prompt iterations (one call was cut off by the token cap and one mislabelled a metric, both fixed). The committed demo fixture holds aggregates and round ids only, with player names removed. Its 18 briefs: 10 written by Muse Spark 1.3 (each passed the validator; generated once on 2026-12-09, stored, not edited by hand) and 8 template text (the model's answer was cut off, rejected by the validator or returned no timing window); the badge on each brief says which. Reading every brief of two full regenerations found errors the validator had passed (OPI written as a win rate, invented compass directions, "buys the Operator", a share given to the wrong hotspot); each became a validator rule (evidence rows 22 to 26). Some AI-written briefs are thin (five have no caveat) |
| FastAPI backend and React/Canvas workbench | VERIFIED: 99 backend tests, 24 UI unit tests and 5 Playwright tests (including layout at 1366x650, 1214x642 and 1280x600) (player, map and side, five metric cards with n and confidence, brief with its source, round selection, export link) pass on a fresh clone; screenshot in `docs/evidence/screenshots/`. Not yet reviewed by a coach; no hosted demo |
| Runs for a judge with no API key | VERIFIED on a fresh clone in an empty folder (2026-12-09): `make setup`, `make test` and `make demo` work with no GRID data, no network and no key. Needs Python 3.12+ and Node 20+ |

## Run it

Needs Python 3.12+ and Node 20+ (Node only builds the UI). Tested on Python 3.14.7 and Node 24.22 only; older versions are untested. No API key, no GRID data and no network are needed for the demo.

```
git clone https://github.com/LordArris2025/qubro-valsniper.git
cd qubro-valsniper
./demo.sh      # sets everything up the first time, starts the app, opens your browser
```

`./demo.sh` creates the Python environment, installs the backend, builds the UI (needs Node once), starts the app on a free port (8000 or the next one), waits until it answers and opens Chrome, or your default browser. Options: `--no-open`, `--port N`, `--live`, `--rebuild`, `--help`; set `BROWSER=firefox` to choose a browser. Ctrl+C stops it. On Windows use Git Bash or WSL. The same thing in two steps: `make setup` then `make demo` (open http://127.0.0.1:8000 yourself).

The demo reads `fixtures/llm_cache/demo.sqlite`: aggregate profiles of three players (ids only), map outlines drawn from fight density, and the briefs. The badge in the top bar says OFFLINE DEMO.

Other targets: `make test` (pytest, ruff, UI unit tests, build and the Playwright smoke test), `make live` (needs the local database), `make ingest` (builds `data/valsniper.duckdb` from `data/grid`, about 30 minutes), `make fixtures` (rebuilds the demo file; with `MUSE_API_KEY` set the briefs are written by the live model). Copy `.env.example` to `.env` to use a key; without one the app uses the cache and the template. Requests to try in PyCharm: `backend/http/api.http`.

Full GRID data is optional and is not redistributed here. See [data/README.md](data/README.md).

## Documentation

- [System documentation (PDF, English)](docs/system/Qubro_ValSniper_System_Documentation.pdf): architecture, system flow, data model, ingestion, spatial model, metrics, AI layer, API, frontend, build and test, security, limits. Rebuild it with `python scripts/build_system_doc.py` (needs Node and the frontend dependencies for the PDF step).
- [Methodology](docs/METHODOLOGY.md), [metric definitions](docs/METRICS.md), [independent audit](docs/AUDIT.md), [evidence log](docs/evidence/EVIDENCE_LOG.md).

## Built with JetBrains

Status as of 2026-12-09, stated exactly:

- **PyCharm Professional**: the project IDE; its Agents panel hosts the Claude agent (screenshots: `docs/evidence/screenshots/pycharm-agents-panel-2026-12-09.png`, `pycharm-agent-sessions-panel-2026-12-09.png`, `pycharm-project-tree-and-agent-chat-2026-12-09.png`). The debugger, Database tool, HTTP Client and profiler have **not been shown yet**; `backend/http/api.http` is ready for the HTTP Client, and screenshots will be added only when those features are really used.
- **JetBrains Air (Claude agent)**: wrote the code and docs so far; every such commit is tagged `[JB:Air]`, and the human reads the diffs and runs the push (evidence rows 2 to 9 in [docs/evidence/EVIDENCE_LOG.md](docs/evidence/EVIDENCE_LOG.md)).
- **Junie** (Chat in PyCharm, working in a separate git worktree): **one session so far**. It wrote the UI unit tests for the Canvas drawing and the formatting helpers (22 new tests, about two minutes), a human committed them under `[JB:Junie]`, and the Air agent re-ran them (evidence log row 15; screenshots `junie-session-*.png`). The other bounded tasks in [docs/junie/TASKS.md](docs/junie/TASKS.md) have not been run. `.junie/guidelines.md` holds the project rules Junie reads.

`.idea/` and `.junie/guidelines.md` are committed as supporting evidence (no secrets); there is no `.air/` folder in this project. What each tool did, with dated sessions, is in [AI_SHOWCASE.md](AI_SHOWCASE.md).

## Layout

```
backend/        Python 3.12 package, FastAPI app, tests (built with JetBrains Air in PyCharm)
frontend/       React + Vite + Canvas 2D workbench
data/           README and a small sample (full GRID data is downloaded separately)
fixtures/       committed LLM response cache and demo fixtures
docs/           blueprint, metrics, data validation, build plan, build prompts, evidence
scripts/        evidence checker, commit-tag hook, report generator
```

## Licence and IP

AGPL-3.0, see [LICENSE](LICENSE). Third-party components: [THIRD_PARTY.md](THIRD_PARTY.md). Radar views are original minimal vector diagrams; no Riot Games artwork, logos or audio are used. Qubro ValSniper is an independent project and is not endorsed by or affiliated with Riot Games, Cloud9, GRID or JetBrains. VALORANT is a trademark of Riot Games, Inc.
