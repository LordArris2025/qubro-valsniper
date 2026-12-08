# Build plan

Today when this was written: 8 Dec 2026. Hard deadline: 12 Jan 2027, 11:00 PT (13 Jan 2027, 03:00 MYT). Aim to submit by 10 Jan 2027.

Suggested calendar (move the whole block if you start later; do not eat the buffer):

| Days | Dates (if Day 1 = 20 Dec) | Phase | Gate to pass |
|---|---|---|---|
| Before Day 1 | now to 19 Dec | Setup: PyCharm Pro + trial codes, Air/Junie working, GRID data downloaded, repo pushed public, first evidence rows | Junie or Air completes one small task in this repo and it is logged |
| 1 to 2 | 20 to 21 Dec | Phase 0: data discovery | `docs/DATA_REPORT.md` filled; METRICS updated |
| 2 to 4 | 21 to 23 Dec | Phase 1: ingestion | Parse N series into DuckDB; tests green |
| 5 to 8 | 24 to 27 Dec | Phase 2: spatial transform and five metrics | Each metric has a hand-verified unit test and runs on real series |
| 9 to 10 | 28 to 29 Dec | Phase 3: LLM layer, cache, fixtures | Full dossier JSON validated, runs offline from cache |
| 11 to 14 | 30 Dec to 2 Jan | Phase 4: API and workbench; freeze | Judge can go from player pick to briefing card in under a minute |
| Buffer | 3 to 10 Jan | Phase 5: README run steps, METHODOLOGY, AI_SHOWCASE, video, repo audit, Devpost | `scripts/check_evidence.py` passes; fresh-clone test passes |

## Rules
- If a phase slips more than one day, apply the sacrifice order: DBSCAN to grid bins, then drop Re-Peek or UDV if the data lacks the events, then simplify the briefing export. Never cut the UI.
- Freeze features on Day 14. After that only bug fixes and docs.
- Do a fresh-clone test on a clean machine or folder at least twice: once at the freeze, once before submitting.

## Devpost submission checklist
- [ ] Public repo URL; LICENSE detected in the GitHub About box (AGPL-3.0)
- [ ] `.idea/`, `.junie/`, `.air/` committed and free of secrets
- [ ] Text description naming each JetBrains tool and what it did (copy from `AI_SHOWCASE.md`)
- [ ] Methodology write-up (`docs/METHODOLOGY.md`)
- [ ] Working project: run steps in README (and hosted demo if built)
- [ ] YouTube video, public, under 3 minutes, no copyrighted music or third-party trademarks
- [ ] Category: Category 1 (VAL/GC)
- [ ] Bonus: link to `AI_SHOWCASE.md` in the repo
- [ ] Everything in English
- [ ] Draft saved early; final submitted before the deadline
