# Phase 5: polish and submission

Part A (builder): README run steps, smoke tests, docs. Part B (architect-level, fresh session): audit.

```
Part A. Context: whole repo.
- Finish README.md: real status table, exact run steps verified from a fresh clone, screenshots from the running app.
- Write docs/METHODOLOGY.md validation and limits sections from actual results only.
- Make `make demo` and `make test` reliable. Add a CI workflow only if it passes.
- Update COMPLIANCE.md statuses, THIRD_PARTY.md (all dependencies and licences), JUDGES.md (30-second way to try it).

Part B. Fresh session, do not trust earlier summaries. Audit:
1. Recompute three metrics by hand from raw data for three players; compare with the app.
2. Check the LLM validator by feeding it a bad citation.
3. Check LICENSE is the full AGPL-3.0 text; check no secrets, no raw GRID data, no Riot assets in the repo or git history.
4. Run scripts/check_evidence.py and fix every failure.
5. Fresh-clone test: clone to an empty folder, follow README only, record the result.
Write findings to docs/AUDIT.md; fix what is found.
```

PyCharm/Air evidence: the audit session is a good Air showcase (reviewed diffs of the fixes).
