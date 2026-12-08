# AI Showcase: how JetBrains tools built Qubro ValSniper

Bonus track: Best AI-Powered Workflow Story. This file is written during the build from real sessions, and every claim points to a log row, a commit or a screenshot. Sections marked TO COMPLETE stay empty until the work happened.

## Disclosure (read first)
- The repository scaffold (documentation, blueprint conversion, build prompts, evidence scripts, licence file, git init) was prepared in a Claude chat session on 8 to 9 Dec 2026, **outside the IDE**, before any application code existed. It is logged as row 1 of [docs/evidence/EVIDENCE_LOG.md](docs/evidence/EVIDENCE_LOG.md) and the commit is tagged `[Scaffold]`.
- All application code (`backend/`, `frontend/`) is built inside JetBrains tools. Commits carry tool tags, summarised in [docs/evidence/COMMIT_STATS.md](docs/evidence/COMMIT_STATS.md) (generated).

## Toolchain
| Tool | Used for | Evidence |
|---|---|---|
| PyCharm Professional | Debugger on spatial math, Database tools on DuckDB, HTTP Client for the API, profiler, run configurations | TO COMPLETE |
| JetBrains Air | Agent tasks (Claude) with reviewed diffs: ingestion, metrics, UI | TO COMPLETE |
| Junie | Tests, refactors, review passes | TO COMPLETE |

## Workflow
Phase prompts in [docs/build-prompts/](docs/build-prompts/00_HOW_TO_USE.md); project rules in [.junie/guidelines.md](.junie/guidelines.md). Each phase has a gate, and nothing moves on until tests pass.

## Stories (TO COMPLETE, one per phase, real examples only)
1. **Schema discovery.** What the agent found in the GRID files, what surprised us, time compared with doing it by hand.
2. **Spatial math.** A bug the debugger exposed; the agent's first attempt and our correction.
3. **Grounding validator.** A case where the model invented a round and the validator caught it.
4. **UI iteration.** Before and after screenshots, number of review rounds.
5. **A change we rejected** and why.

## Numbers (TO COMPLETE from COMMIT_STATS.md)
Commits by tool, sessions logged, tests, lines reviewed.

## What did not work
TO COMPLETE. Honest failures are part of the story.
