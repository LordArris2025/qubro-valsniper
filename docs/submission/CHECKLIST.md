# Submission checklist

Deadline: **12 Jan 2027, 11:00 PT** (13 Jan 2027, 03:00 MYT). Target: submit by 10 Jan.

## Done and verified
- [x] Public repository with source, instructions and an open-source licence file (pushed 2026-12-09)
- [x] Offline demo from a fresh clone: `./demo.sh` (also `make setup`, `make test`, `make demo`)
- [x] Methodology write-up: `docs/METHODOLOGY.md`
- [x] Bonus write-up: `AI_SHOWCASE.md` (real examples, including failures)
- [x] No keys, no raw GRID data, no Riot assets in the tree or git history (independent audit, `docs/AUDIT.md`)
- [x] `.idea/` and `.junie/guidelines.md` committed; no `.air/` folder exists (the rules say "encourage", not require)

## Only the human can do
- [ ] **Rotate the Muse API key** (the old one was pasted in a chat)
- [ ] Replace `LICENSE` with the canonical text: `curl -fsSL https://www.gnu.org/licenses/agpl-3.0.txt -o LICENSE`; then check the GitHub About box shows AGPL-3.0
- [ ] Make sure the GitHub repository is **public**
- [ ] More PyCharm evidence, only if really done: Database tool, debugger on a unit test, HTTP Client (`backend/http/api.http`), each with a screenshot in `docs/evidence/screenshots/` and a log row
- [x] Junie session T1 done and logged (row 15). Optional: another task from `docs/junie/TASKS.md` (T3 is the next safest); update the Junie lines only after a real, logged session
- [ ] Optional: AI-written demo briefs: `read -s MUSE_API_KEY; export MUSE_API_KEY; make fixtures`, then rebuild and review the file before committing
- [ ] Optional: ask someone who knows the game to review the interface and metrics for 10 minutes; record what they said in the evidence log
- [ ] Record the video (`VIDEO_SCRIPT.md`), upload as **public** to YouTube, no music
- [ ] Fill the Devpost form from `DEVPOST_TEXT.md`; paste the YouTube link; paste the repository link; add the bonus link; save a draft early
- [ ] Re-read the GRID data licence once more before submitting (aggregates only in the repo; no data redistribution)
- [ ] Last fresh-clone test the day before submitting: clone into an empty folder, `./demo.sh --no-open`, open `/api/status`
- [ ] Update `README.md` and `JUDGES.md` with the video link (they still say PENDING)

## Final push
`owner/git-update.sh "[Manual] submission: video link and final checks"` after the steps above.
