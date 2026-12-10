# Handover: Qubro ValSniper (state at the end of the first agent session, 2026-12-09)

Read this first, then `AGENTS.md`, `.junie/guidelines.md`, `docs/evidence/EVIDENCE_LOG.md`, `docs/AUDIT.md` and `docs/submission/CHECKLIST.md`. Everything below was checked against the repository on 2026-12-09; where something is unknown it says so.

## 1. What this is
Qubro ValSniper: a VALORANT Operator (sniper) tendency profiler for the Cloud9 x JetBrains "Sky's the Limit" Hackathon 2026, Category 1. It turns the official GRID feed (857 series) into per-player, per-map, per-side dossiers: five metrics with n and confidence, an original minimap, evidence rounds, and a counter-play brief that can only cite rounds it was given. **Deadline: 12 Jan 2027, 11:00 PT (13 Jan 03:00 Malaysia time). Target: submit by 10 Jan.**

Repository (public, AGPL-3.0): `github.com/LordArris2025/qubro-valsniper`. Local path: `/Users/zlourdautumm/Desktop/UltraProject2027_linux/qubro-valsniper`. At the time of writing `main` equals `origin/main`.

## 2. Get going in five minutes
```bash
cd /Users/zlourdautumm/Desktop/UltraProject2027_linux/qubro-valsniper
git status -sb && git log --oneline -5
.venv/bin/python -m pytest -q                       # expected 91 passed when this was written; 99 since 2026-12-10 (see EVIDENCE_LOG rows 22 to 26)
(cd frontend && npm test && npm run build && npx playwright test)   # expect 24 unit, 5 browser
python3 scripts/check_evidence.py                   # expect "No failures"
./demo.sh --no-open --port 8199                     # then GET http://127.0.0.1:8199/api/status
```
Without the local machine (only the zip): `./demo.sh` works from a fresh unzip (Python 3.12+, Node 20+); the GRID files and the database are not in the zip and cannot be recreated without the licensed data.

## 3. What is done and verified (pointers)
| Area | State | Evidence |
|---|---|---|
| Data discovery (20-series sample, then all 857) | Done; schema, absent fields and quirks documented | `docs/DATA_REPORT.md`, `DATA_REPORT_PATHS.md`, `DATA_VALIDATION.md` |
| Ingestion to DuckDB | 857 of 857 series, 0 bad lines | evidence rows 4; `backend/src/valsniper/ingest/` |
| Spatial model and five metrics | Hand-computed tests; OPR, OPI, RPA recomputed independently from raw files | `docs/SPATIAL.md`, `docs/METRICS.md`, `docs/AUDIT.md` |
| AI layer (cache, live Muse Spark, template, validator) | Done; 5 real model calls in development; validator hardened after the audit | `backend/src/valsniper/llm/`, evidence rows 6, 7, 13 |
| API and workbench UI | Done; fresh-clone run by the author and by the auditor | evidence rows 8, 12, 16 |
| `./demo.sh` | Tested from a fresh clone with a stub browser | evidence row 12 |
| Independent audit | Done; findings answered | `docs/AUDIT.md`, row 13 |
| Junie | One real session (UI unit tests), human-committed as `[JB:Junie]` | row 15, `docs/junie/` |
| Documents | System documentation PDF, pitch deck PPTX and PDF, Devpost text, video script, captions, checklist | `docs/system/`, `docs/submission/` |
| Tests | 91 backend (99 since 2026-12-10), 24 UI unit, 5 browser | rows 8, 13, 15 |

## 4. What is NOT done (ranked)
### A. Only the human can do these
1. **Rotate the Muse API key** (a key was pasted into the chat once; it is not in the repository or its history). The new key must never be shared with an agent.
2. **Check the GitHub page**: repository is Public and the About box shows AGPL-3.0 (the committed `LICENSE` is byte-identical to the gnu.org text; the GitHub display itself was not confirmed).
3. **Tell the agent whether `./demo.sh` opens Chrome by itself on the Mac** (asked twice, not answered; the browser launch was only tested with a stub).
4. **Record the demo video** (under 3 minutes, public on YouTube, no music, no third-party trademarks; use a clean browser window with one tab) following `docs/submission/VIDEO_SCRIPT.md`.
5. **Fill the Devpost form** from `docs/submission/DEVPOST_TEXT.md`, images in `docs/submission/media/` with captions from `SCREENSHOTS.md`; save a draft early.
6. After the video exists: give the link so README.md and JUDGES.md can replace their two "PENDING" lines.
7. Optional but valuable: real PyCharm screenshots of the Database tool, the debugger on a unit test and the HTTP Client (`backend/http/api.http`), each logged; a second Junie session (`docs/junie/START_HERE.md`, task T3 is the next safest); a 10-minute review of the interface and metrics by someone who knows the game; AI-written demo briefs via `read -s MUSE_API_KEY; export MUSE_API_KEY; make fixtures` on the human's own machine with a NEW key (then review the file before committing).
8. Re-read the GRID data licence once more before submitting (the committed fixture holds only aggregates, real series/round ids, numeric player ids and team names).

### B. The next agent can do these
- Update README, JUDGES, AI_SHOWCASE, DEVPOST_TEXT, VIDEO_SCRIPT and the deck once the human supplies the video link, new screenshots or new Junie work; keep every claim tied to a log row.
- Rebuild generated artefacts after any change (see section 7).
- Final fresh-clone test the day before submission; final `scripts/check_evidence.py`.
- If asked: shorten the deck for the 3-minute video, translate documents, add a CI workflow only if it can be shown to pass.

### C. Things to re-check (claimed or tested only partly)
- The PPTX was rendered only with LibreOffice; PowerPoint or Keynote rendering is untested.
- Neither the system-documentation PDF nor the deck has been reviewed by a human.
- Anchor Concentration and UDV were not independently recomputed (OPR, OPI, RPA were). (Updated 2026-12-10: recomputed from the database tables by `scripts/recompute_ac_udv.py`, 18 of 18 demo profiles matched, evidence row 29; not from the raw files.)
- UDV's flash and smoke ability lists come from game knowledge, not from the data (borderline abilities are excluded).
- Operator "origin" (carried over, bought, picked up) is inferred; 15,712 retraction events are skipped; 497 repeated-victim cases (230 explained by Sage) are unexplained.
- The validator checks numbers, citations and metric context, not qualitative truth; small integers 1 to 3 are always allowed.
- `playerLabel` returns an empty string for an empty-string name (found by Junie; not triggered by the demo, where the name is null).
- Evidence row 15: whether the human read the diff before committing is not recorded; the wording says only "committed".
- Only Python 3.14.7 and Node 24.22 were tested; the stated minimums (3.12, 20) are untested.
- There is no `.air/` folder (the rules only "encourage" `.idea`, `.junie` or `.air`).
- (Updated 2026-12-10) 10 of the 18 demo briefs are written by Muse Spark 1.3 and passed the validator, 8 are template text; the badge says which. Do not claim otherwise.

## 5. Rules (from AGENTS.md and the project, all still binding)
- Never invent GRID fields; never commit raw GRID data, secrets or Riot assets. Keys only via environment variables, never printed.
- **Evidence is real only.** Add a row to `docs/evidence/EVIDENCE_LOG.md` after each working step; never fabricate or backfill; log failures. Do not claim a feature works until a test or run shows it.
- Do not edit `LICENSE`, `scripts/hooks/` or `owner/`. **Do not push**: the human runs `owner/git-update.sh "<[Tag] message>"` from the MAIN folder only (running it inside the `-junie` folder once created stray commits).
- Commit messages start with the tool tag that really produced the change: `[JB:Air]`, `[JB:Junie]`, `[JB:PyCharm]`, `[Manual]`. Junie claims: exactly one task done (UI unit tests); do not say more.
- Every metric keeps a hand-computed test; run pytest and ruff before committing.
- Junie works in the git worktree `../qubro-valsniper-junie` (branch `junie/tasks`); bring its commits to `main` by `git cherry-pick`.

## 6. How the human likes to work
Replies in **simple casual Bahasa Malaysia** (the human said repeatedly "bagi bahasa mudah"), short numbered steps, one thing at a time, exact commands to paste, and honest status including what is unknown. The app, the documents and the Devpost text are in English. The human pastes terminal output back; read it for mistakes (wrong folder, wrong branch) before moving on.

## 7. Tools and how to rebuild generated files
Temporary tools live in `/tmp` and may be gone; recreate them when needed.
- System documentation PDF: `python3 -m venv /tmp/pdfenv2 && /tmp/pdfenv2/bin/pip install pypdfium2 pillow && /tmp/pdfenv2/bin/python scripts/build_system_doc.py` (source `docs/system/content.html`; Playwright from `frontend/node_modules` renders the PDF). To look at pages: render with `pypdfium2`.
- Pitch deck: `mkdir -p /tmp/pptx_build && cd /tmp/pptx_build && npm init -y && npm install pptxgenjs`, then `node scripts/build_deck.mjs` from the repo root (numbers come from git and the repository). Check it by `/Applications/LibreOffice.app/Contents/MacOS/soffice --headless --convert-to pdf --outdir /tmp/deck docs/submission/Qubro_ValSniper_Deck.pptx` and viewing the pages.
- Devpost images: `cd frontend && npm run build && npx playwright test -c playwright.media.config.ts`.
- Demo fixture: `make fixtures` (needs `data/valsniper.duckdb`; live briefs only if `MUSE_API_KEY` is set in the human's shell).
- Database: `python -m valsniper.ingest --data data/grid --db data/valsniper.duckdb --resume` (about 30 minutes for all series; a foreground background-command cap of 30 minutes once stopped a full run, which is why `--resume` exists).

## 8. Pitfalls met so far
macOS screenshot file names contain a narrow no-break space before "AM" (use a glob); `sed -i` needs `''` on macOS; zsh stops on an unmatched glob; the commit-msg hook rejects untagged messages (use `git cherry-pick` to keep tags); editing the repo while a read-only auditor runs confuses it (use a worktree); the human's browser window is shorter than the screen, so test layouts around 1214x640; do not take a tool's summary on trust (re-run the tests and read the code).

## 9. Map of the repository
`backend/src/valsniper/{ingest,spatial,metrics,llm,api}`, `backend/tests`, `backend/http`, `frontend/src`, `frontend/tests/{unit,e2e,media}`, `fixtures/llm_cache/demo.sqlite`, `scripts/` (inspect, ingest helpers, builders for PDF, deck and fixtures), `docs/` (METRICS, METHODOLOGY, SPATIAL, AUDIT, evidence, system, submission, junie, handover), `demo.sh`, `Makefile`, `.env.example`, `http/`.
