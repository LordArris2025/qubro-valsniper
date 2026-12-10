# Submission checklist

Deadline: **12 Jan 2027, 11:00 PT** (13 Jan 2027, 03:00 MYT). Target: submit by 10 Jan.

## Done and verified
- [x] Public repository with source, instructions and the AGPL-3.0 licence file: seen as Public with "AGPL-3.0 license" in a signed-out browser window on 2026-12-09 12:53 MYT (human's screenshot). The human may switch it to private until the final scans; it must be public again before the Devpost submit
- [x] Offline demo from a fresh clone: `./demo.sh` (also `make setup`, `make test`, `make demo`)
- [x] Methodology write-up: `docs/METHODOLOGY.md`
- [x] Bonus write-up: `AI_SHOWCASE.md` (real examples, including failures)
- [x] No keys, no raw GRID data, no Riot assets in the tree or git history (independent audit, `docs/AUDIT.md`); whole-history scan on 2026-12-10 over 59 commits: nothing flagged (evidence row 28); repeat it after the last commit
- [x] `.idea/` and `.junie/guidelines.md` committed; no `.air/` folder exists (the rules say "encourage", not require)

## Only the human can do
- [ ] **Rotate the Muse API key** (the old one was pasted in a chat)
- [ ] Replace `LICENSE` with the canonical text: `curl -fsSL https://www.gnu.org/licenses/agpl-3.0.txt -o LICENSE`; then check the GitHub About box shows AGPL-3.0
- [ ] Make sure the GitHub repository is **public**
- [ ] More PyCharm evidence, only if really done: Database tool, debugger on a unit test, HTTP Client (`backend/http/api.http`), each with a screenshot in `docs/evidence/screenshots/` and a log row
- [x] Junie session T1 done and logged (row 15). Optional: another task from `docs/junie/TASKS.md` (T3 is the next safest); update the Junie lines only after a real, logged session
- [x] AI-written demo briefs: 10 of 18 written by Muse Spark 1.3, 8 template; every brief read (evidence rows 22 to 26). Rebuild the fixture only with a key and read the result again
- [ ] Optional: ask someone who knows the game to review the interface and metrics for 10 minutes; record what they said in the evidence log
- [ ] Record the video (`VIDEO_SCRIPT.md`), upload as **public** to YouTube, no music
- [ ] Fill the Devpost form from `DEVPOST_TEXT.md`; paste the YouTube link; paste the repository link; add the bonus link; save a draft early
- [ ] Re-read the GRID data licence once more before submitting (aggregates only in the repo; no data redistribution)
- [ ] Last fresh-clone test the day before submitting: clone into an empty folder, `./demo.sh --no-open`, open `/api/status` (done once on 2026-12-10 at commit 117626b, evidence row 28; repeat after the final commit)
- [ ] Update `README.md` and `JUDGES.md` with the video link (they still say PENDING)

## Final push
`owner/git-update.sh "[Manual] submission: video link and final checks"` after the steps above.
