# Agent instructions (Junie, Air and other coding agents)

Read [.junie/guidelines.md](.junie/guidelines.md). It is the single source of project rules; this file exists so agents that look for `AGENTS.md` find it.

Short version:

1. Source of truth for what to build: `docs/BLUEPRINT.md`, `docs/METRICS.md`, `docs/DATA_VALIDATION.md`.
2. Work phase by phase from `docs/build-prompts/`. Do not start a phase before the previous gate passes.
3. Never invent GRID fields. If a field is not in the real data, stop and record it in `docs/DATA_REPORT.md`.
4. Never commit secrets or raw GRID data.
5. Tag every commit with `[JB:Junie]`, `[JB:Air]`, `[JB:PyCharm]` or `[Manual]`.
