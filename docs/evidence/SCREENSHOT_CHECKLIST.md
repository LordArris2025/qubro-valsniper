# Screenshot checklist (human, PyCharm / Air)

Only real captures. Save under `docs/evidence/screenshots/` and put the path in the matching row of `EVIDENCE_LOG.md`. The agent cannot take these; if a step was not done in PyCharm, leave it blank rather than log it.

## Done work still missing a capture
| Evidence row | What to capture in PyCharm | Done? |
|---|---|---|
| 2 (Phase 0) | Run `scripts/inspect_grid.py` from PyCharm; open one raw line of `data/grid/val/events_2748743_grid.jsonl.zst` in the Python console or debugger (structure only, no need to show a full line) | |
| 2 (Phase 0) | `docs/DATA_REPORT.md` open in PyCharm, section 5 (no shot / blind events) | |
| 3 (Phase 0) | `docs/METRICS.md` OPR and UDV sections in the diff view | |
| 1-3 | The Air chat/prompt and the diff review for each session | |

## Per phase (to fill as the phases happen)
| Phase | PyCharm evidence |
|---|---|
| 1 | Database tool showing the DuckDB tables; profiler run over ~20 series with the time noted |
| 2 | Debugger variables view stepping through one metric on a real round; data viewer on the cluster arrays |
| 3 | Run configuration for the LLM provider; test run showing the citation validator rejecting a bad ID |
| 4 | Frontend run configuration and the app in the browser at 1366x768 |
| 5 | `scripts/check_evidence.py` output; fresh-clone test |

## Rules
- Do not backfill: log a screenshot only for a session where it was really taken.
- Each log row names the tool that did the work: `JetBrains Air (agent)` for what the agent wrote, `PyCharm` for what you ran or debugged yourself.
