# AI Showcase: how JetBrains tools built Qubro ValSniper

Bonus track: Best AI-Powered Workflow Story. This file is written during the build from real sessions, and every claim points to a log row, a commit or a screenshot. Sections marked TO COMPLETE stay empty until the work happened.

## Disclosure (read first)
- The repository scaffold (documentation, blueprint conversion, build prompts, evidence scripts, licence file, git init) was prepared in a Claude chat session on 8 to 9 Dec 2026, **outside the IDE**, before any application code existed. It is logged as row 1 of [docs/evidence/EVIDENCE_LOG.md](docs/evidence/EVIDENCE_LOG.md) and the commit is tagged `[Scaffold]`.
- All application code (`backend/`, `frontend/`) is built inside JetBrains tools. Commits carry tool tags, summarised in [docs/evidence/COMMIT_STATS.md](docs/evidence/COMMIT_STATS.md) (generated).

## Toolchain
| Tool | Used for | Evidence |
|---|---|---|
| PyCharm Professional | Project IDE and Agents panel that hosts the Claude agent. Debugger, Database tool, HTTP Client, profiler and run configurations: not shown yet | `docs/evidence/screenshots/pycharm-agents-panel-2026-12-09.png`; the rest TO COMPLETE |
| JetBrains Air | Agent tasks (Claude) with reviewed diffs: data discovery, ingestion, metrics, LLM layer, API and UI, all commits tagged `[JB:Air]` | evidence rows 2 to 10; `docs/evidence/COMMIT_STATS.md`; `docs/evidence/screenshots/pycharm-agent-sessions-panel-2026-12-09.png` |
| Junie | Not used so far (CLI not installed on 2026-12-09). Prepared: bounded tasks in `docs/junie/TASKS.md` | none yet |

## Workflow
Phase prompts in [docs/build-prompts/](docs/build-prompts/00_HOW_TO_USE.md); project rules in [.junie/guidelines.md](.junie/guidelines.md). Each phase has a gate, and nothing moves on until tests pass.

## Stories (TO COMPLETE, one per phase, real examples only)
1. **Schema discovery** (written 2026-12-09, evidence rows 2 and 4). The agent streamed 20 of 857 series and answered the validation checklist from counts: no shot events and no blind events exist, flash/smoke data is cast-only, and the end-of-buy-phase inventory (the only way to see who holds an Operator) sits in `seriesState.games[].teams[].players[]`, not in the event actor or target. The full ingest later showed stub games and retraction events the sample had hidden. Time against doing it by hand was not measured, so no speed-up is claimed.
2. **Spatial math** (evidence row 5; the debugger part is still TO COMPLETE). The agent's first grid-size table looked clean (stability rising to 0.80) but was an artefact of sample size; it re-measured against a same-n random baseline and found the real signal is weak (median +4 points). That changed the product: Anchor Concentration is now always shown next to its map baseline.
3. **Grounding validator** (evidence row 7). The first live brief that passed the validator said the player "converted at 46% accuracy". 46% was Anchor Concentration, a real number with the wrong meaning. The validator only checked that numbers exist in the input, so a rule was added that a number must sit in a sentence naming its metric, with a test built from that exact case. The first version of the rule rejected the agent's own template (a sentence split at a semicolon, a missing keyword), which tests caught. It still cannot catch every mislabel (for example `located kills` for a share that includes deaths).
4. **UI iteration** (evidence row 8). The agent rendered the page in a real browser through a Playwright smoke test and looked at the screenshot. One review round found three defects: a template brief labelled `Cached brief` (judges could have taken it for AI text), a brief panel too small to read, and oversized player cards. All three were fixed and the screenshot retaken. The "before" image was overwritten by the test, so no before/after pair is claimed.
5. **A change we rejected** and why.

## Numbers (TO COMPLETE from COMMIT_STATS.md)
Commits by tool, sessions logged, tests, lines reviewed.

## What did not work
Real failures so far, each with its evidence row or commit:
- **Real data almost committed.** Before reading the data licence the agent put about 60 rows of real events into `DATA_REPORT.md`. The human's request to check the download against the official starter repo surfaced the licence; the commit was amended before any push and the generator now writes counts only (evidence row 3).
- **A misleading statistic.** The raw split-half table in the grid experiment rose with grid size for the wrong reason (row 5).
- **A wrong sentence the validator could not catch.** The template compared the busiest single cell with the map norm for the top 3 cells. Every number was in the input, so the grounding validator passed it; it was found only by reading the output on real data, then fixed and tested (row 6).
- **A background job killed by a time limit.** The full 857-series ingest stopped at 793 because of the 30-minute background cap, not an error; `--resume` was added (row 4).
- **An API the agent could not know.** Nothing in the repository documents the Muse Spark request format, so the live client is marked unverified instead of guessed (row 6).
- **Live model:** the first live answers were either number-free, unrounded, cut off by the token cap or mislabelled; three prompt iterations and two code fixes were needed before the answers read well and passed. Output quality is still the model's: the template is safer, the model reads better.
