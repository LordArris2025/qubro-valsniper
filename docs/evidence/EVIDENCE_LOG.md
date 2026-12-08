# Evidence log

One row per real working session. Add rows only when a session actually happens. Do not pre-fill.

Row 1 is recorded for transparency: the repository scaffold was prepared in a chat session before any application code existed. All application code under `backend/` and `frontend/` is to be built in JetBrains tools and logged below it.

| # | Date (MYT) | Tool | Model | Phase | Task given | What changed (commit) | What I corrected or rejected | Screenshot |
|---|---|---|---|---|---|---|---|---|
| 1 | 2026-12-08 | none (Claude chat, outside the IDE) | Claude | Scaffold | Prepared docs, build prompts, evidence kit, git init | commit tagged [Scaffold] | n/a | n/a |
| 2 | 2026-12-09 | JetBrains Air (Claude Code agent) | Sonnet 5.5 | Phase 0 | Data discovery: write scripts/inspect_grid.py, run on 20 series, answer DATA_VALIDATION rows 1-11 | scripts/inspect_grid.py, docs/DATA_REPORT.md, docs/DATA_REPORT_PATHS.md, DATA_VALIDATION answers, METRICS.md RPA fallback + pending-decision notes (commit tagged [JB:Air]) | Human interrupted my first exploratory survey command, I stopped and re-read the attached files (nothing new). First full run crashed at report time on null money/loadout values (fixed). Coordinate ranges were contaminated by series-start/end events (fixed: live player events only). Report was 575 KB, split paths into a second file. Operator kill totals could not be cross-checked against a final tally (field absent). OPR and UDV definitions are NOT changed; waiting for the human. Rows 1-10 answered from data; row 11 (terms) unanswered. | none yet (human to add PyCharm console/Database screenshot) |
