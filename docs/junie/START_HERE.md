# Run a real Junie session (about 20 minutes)

Goal: a genuine Junie session that produces reviewed, tested changes, so the repository can truthfully say Junie was used. Nothing about Junie is claimed anywhere until you finish step 7.

## Steps (Junie Chat inside PyCharm; nothing to install)
1. In PyCharm: **File > Open**, choose `/Users/zlourdautumm/Desktop/UltraProject2027_linux/qubro-valsniper-junie`, and open it in a **New Window**. (It is a separate working copy on branch `junie/tasks`, already set up with the Python environment and the UI dependencies; the main window and the other agent are not disturbed.)
2. Open the **Agents** tool window, pick **Junie** (Chat), and start a **new session**.
3. Paste the block **PASTE 1** below. Wait for Junie to finish. Read what it changed (use **Review Code** or the diff view). Reject anything that weakens a test or touches a forbidden path.
4. In the terminal of that window run: `.venv/bin/python -m pytest -q && .venv/bin/ruff check backend` and `cd frontend && npm test && npm run build && cd ..`.
5. Take screenshots into `docs/evidence/screenshots/` of that window: (a) the Junie session with the prompt and its answer, (b) the diff, (c) the test run. Name them `junie-session-t1-...png`, `junie-diff-t1-...png`, `junie-tests-t1-...png`.
6. Commit **as yourself**, because you reviewed and accepted Junie's change (the tag says which tool produced the change):
   `git add -A && git commit -m "[JB:Junie] frontend: unit tests for draw and format helpers"`
7. Tell the main agent: "Junie T1 done, here is what it did, I corrected/rejected this". It will merge the branch, write the evidence row from **your** account (what Junie got right, what you corrected or rejected, what failed) and update the README, the PDF and the Devpost text. Do not write the evidence row before the session happens.
8. Optional second session: repeat with **PASTE 2** (backend edge-case tests).

If Junie cannot do something, or produces something wrong, that is useful evidence too: say so and it will be logged.

## PASTE 1 (frontend unit tests)
```
Read AGENTS.md and .junie/guidelines.md first. Work only in this folder (a git worktree on branch junie/tasks).
Do not edit LICENSE, scripts/hooks/, owner/, fixtures/, docs/evidence/ or anything under data/. Never add GRID data or secrets.
Do not commit: leave the changes in the working tree for me to review.
If a test fails and you cannot fix it, stop and tell me; do not weaken or delete a test.

Task T1: add vitest unit tests in frontend/tests/unit/ for frontend/src/lib/draw.ts and extend the tests for frontend/src/lib/format.ts.
- cellAt: the four corners, the edges (x = width, y = height), points outside the map return null, and orientation (y up: a point at the top of the canvas is in the highest row).
- drawScene: use a fake CanvasRenderingContext2D that records calls. Check that it clears the canvas first, draws footprint cells, heat cells and the anchor rings, and draws the selected round's points last (highlighted). Check that with no footprint and no heat it still runs without error.
- format.ts: add cases for pct, signed, playerLabel, refKey and numberDetail (missing key, non-number).
At least 10 new tests. Do not change the behaviour of the source files; if you must export something only to test it, say so.
Finish by running `cd frontend && npm test && npm run build` and report the exact results.
```

## PASTE 2 (backend edge cases for ingestion)
```
Read AGENTS.md and .junie/guidelines.md first. Work only in this folder (a git worktree on branch junie/tasks).
Do not edit LICENSE, scripts/hooks/, owner/, fixtures/, docs/evidence/ or anything under data/. Never add GRID data or secrets.
Do not commit: leave the changes in the working tree for me to review.
If a test fails and you cannot fix it, stop and tell me; do not weaken or delete a test.

Task T3: add tests in backend/tests/ for valsniper.ingest.extract (extract_series) using only the synthetic builders in valsniper.synthetic (write_series accepts extra_raw_lines, raw JSON lines appended to the main feed).
- a retraction event (an event whose type contains "!") is skipped and counted in SeriesRows.skipped["retraction_events"];
- a second grid-started-feed event starts session 2 (rows get session 2, session count is 2);
- a kill event before any game-started-round is skipped and counted;
- a damage event naming two different weapon sources gives weapon None, and its amount is the sum.
If a test reveals a bug in the source, do not fix the source: describe it in docs/junie/FINDINGS.md.
Finish by running `.venv/bin/python -m pytest -q && .venv/bin/ruff check backend` and report the exact results.
```
