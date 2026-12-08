# How to use these prompts

These prompts are what you paste into **JetBrains Air** (or Junie) with the repo open in PyCharm. They are written for a Claude builder agent (Sonnet 5.5). For the architect-type phases (0, parts of 2 and 3, the audit in 5) use the strongest model your Air model picker offers, if you have one; otherwise use Sonnet 5.5 for everything.

## Per-session routine (this is the evidence)
1. Open the repo in PyCharm. Start an Air/Junie task. Paste the phase prompt (one task at a time, not the whole file).
2. Read the diff before accepting. Reject or ask for changes when something is wrong. Keep one example of a rejected or corrected change per phase for `AI_SHOWCASE.md`.
3. Run tests and, where relevant, the debugger, Database tool, HTTP Client or profiler in PyCharm.
4. Commit with a tag: `[JB:Air]`, `[JB:Junie]`, `[JB:PyCharm]` or `[Manual]`. Install the hook once: `git config core.hooksPath scripts/hooks`.
5. Add a row to `docs/evidence/EVIDENCE_LOG.md` and drop a screenshot into `docs/evidence/screenshots/` (see `docs/evidence/README.md` for naming).
6. Commit the `.idea/`, `.junie/` and `.air/` changes the tools produce, after checking they contain no keys.

## Rules every prompt inherits
Read `.junie/guidelines.md` and `docs/BLUEPRINT.md` first. No invented GRID fields. No secrets. Tests for every metric. Tag commits.

## Order
`01_phase0_data_discovery.md`, `02_phase1_ingestion.md`, `03_phase2_spatial_metrics.md`, `04_phase3_llm_layer.md`, `05_phase4_api_ui.md`, `06_phase5_polish_submission.md`.
