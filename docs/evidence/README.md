# JetBrains evidence kit

Judges score "how thoroughly and skillfully the project uses JetBrains tools". This folder is how that is shown. **Everything recorded here must have really happened.** Do not backfill rows, do not stage sessions, do not edit timestamps. An honest, smaller log beats a fabricated large one, and repository history and committed tool folders are easy to cross-check.

## What counts as evidence
1. **Committed tool folders:** `.idea/` (project config, run configurations, `.idea/runConfigurations/`, code style, inspection profiles, HTTP Client `.http` files), `.junie/` (guidelines and whatever Junie writes), `.air/` (whatever Air writes). They appear naturally once you work in the tools.
2. **Commit tags:** every commit starts with `[JB:Air]`, `[JB:Junie]`, `[JB:PyCharm]` or `[Manual]` (enforced by `scripts/hooks/commit-msg`). `python scripts/evidence_report.py` turns the history into `docs/evidence/COMMIT_STATS.md`.
3. **Session log:** one row per working session in `EVIDENCE_LOG.md`.
4. **Screenshots:** `docs/evidence/screenshots/NN_YYYY-MM-DD_tool_topic.png` (for example `07_2026-12-22_air_ingestion-diff.png`). Capture: the agent task and prompt, the diff review (including a rejected or edited change), the PyCharm debugger on the spatial math, the Database tool on the DuckDB tables, the HTTP Client calls, the profiler, test runs.
5. **Showcase narrative:** `AI_SHOWCASE.md` (bonus prize), with real examples: what the agent got right, what you corrected, time saved.

## Per-session routine
1. Before: note the time and the task.
2. During: take a screenshot at the key moment (prompt, then diff).
3. After: commit with a tag, add the log row, commit the evidence.

## Secrets
Before pushing, run `python scripts/check_evidence.py`. It scans tracked files, including `.idea/`, `.junie/` and `.air/`, for API-key-looking strings. Keep keys in environment variables or git-ignored files such as `http-client.private.env.json`.

## Video
The last 40 seconds of the demo video should show the evidence on screen: Air or Junie task, a reviewed diff, a PyCharm debugger or Database tool view, and the commit-tag stats.
