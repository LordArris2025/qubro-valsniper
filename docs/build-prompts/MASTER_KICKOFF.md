# Master kickoff prompt for JetBrains Air / Junie (paste this first)

Save this file as `docs/build-prompts/MASTER_KICKOFF.md` in the repo. For the first session, paste the block below into Air (or Junie) with the repo open in PyCharm.

```
You are the lead builder for "Qubro ValSniper", a VALORANT Operator (sniper) tendency profiler for pre-match coaching, entered in the Cloud9 x JetBrains: Sky's the Limit Hackathon 2026 (Category 1, VAL/GC, Operator Tendency & Sniper Profiler). Deadline: 12 Jan 2027, 11:00 PT. We are building it from scratch in this repository, inside JetBrains tools, and the judges will check that.

READ FIRST, in this order:
1. .junie/guidelines.md (project rules)
2. docs/BLUEPRINT.md (what to build; section 8 overrides the original proposal)
3. docs/METRICS.md (exact metric definitions)
4. docs/DATA_VALIDATION.md (Phase 0 checklist)
5. docs/BUILD_PLAN.md and docs/build-prompts/ (one prompt per phase)
6. _reference/ if present: the original proposal PDF, the hackathon page, the Official Rules, and the documentation of a previous project (style model only).

WHAT SUCCESS LOOKS LIKE
A coach picks an opposing Operator player and a map and gets, in under a minute: five defined metrics with sample size and confidence, a minimap of anchor positions, the evidence rounds behind each claim, and an AI-written counter-play brief that can cite only rounds present in its input. It must run for a judge from a fresh clone with no API key and no full GRID download (committed fixtures + response cache + template fallback). The UI must feel finished: Design and Presentation are scored.

NON-NEGOTIABLE RULES
1. Never invent GRID fields. Discover the real schema first (Phase 0). If a field a metric needs does not exist, say so, write it in docs/DATA_REPORT.md, and change docs/METRICS.md to the documented fallback.
2. All numbers shown come from Python/DuckDB. The LLM only writes explanations from supplied aggregates and may cite only supplied evidence IDs; a validator rejects anything else.
3. No secrets in git. Keys only via environment variables. No raw GRID data in git (data/grid/ is ignored). No Riot Games artwork, logos, map images or audio: original minimal vector diagrams only.
4. Every metric has a unit test with a hand-computed expected value. Run pytest before each commit.
5. Commits are small and start with a tool tag: [JB:Air], [JB:Junie], [JB:PyCharm] or [Manual], matching what actually produced the change. The commit-msg hook enforces the tag.
6. EVIDENCE IS REAL ONLY. After each session add a row to docs/evidence/EVIDENCE_LOG.md (date, tool, model, phase, task, what changed, what was corrected or rejected, screenshot path). Never fabricate, backfill or embellish sessions, results, timings or screenshots. If something failed, log that. Do not claim a feature works until a test or a run proves it, and then mark it VERIFIED in README.md.
7. Do not edit LICENSE, scripts/hooks/, or owner/. Do not push; the human runs owner/git-update.sh.

HOW TO WORK
- Go phase by phase (0 to 5). Do not start a phase until the previous gate in docs/BUILD_PLAN.md passes. At each gate, stop and report: what was built, test results, what is uncertain.
- Show diffs for review; prefer many small tasks to one big one. When you are unsure about a data meaning or a design trade-off, stop and ask instead of guessing.
- If time is short use the sacrifice order in docs/BUILD_PLAN.md (DBSCAN to grid bins first). Never cut the UI.
- Keep AI_SHOWCASE.md honest: add real examples (what you got right, what the human corrected, what failed) as they happen.

START NOW with Phase 0: open docs/build-prompts/01_phase0_data_discovery.md and carry it out. The real GRID files are in data/grid/ (git-ignored). If that folder is empty or missing, stop and tell me; do not fabricate data. Finish by reporting the answers to docs/DATA_VALIDATION.md rows 1 to 11 and which metrics are affected.
```

## Notes for the human
- Use the strongest model your Air picker offers for Phase 0 and the audit in Phase 5; Sonnet 5.5 for the rest.
- Open one task per phase prompt rather than pasting all prompts at once.
- After each session: screenshot the prompt and the diff review, add the log row, then `owner/git-update.sh "[JB:Air] message"`.
