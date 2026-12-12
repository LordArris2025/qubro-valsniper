# Compliance: rule to evidence

Project: Qubro ValSniper. Hackathon: Cloud9 x JetBrains: Sky's the Limit 2026. Category 1 (VAL/GC). Status words: VERIFIED (checked, with evidence), PLANNED, PENDING.

| Rule (Official Rules) | Evidence | Status |
|---|---|---|
| Built with at least one JetBrains tool | PyCharm (IDE and Agents panel), JetBrains Air (Claude agent) and Junie (one session, UI unit tests, log row 15); [docs/evidence/](docs/evidence/README.md) | PARTIAL: see the evidence log and `docs/evidence/screenshots/`; PyCharm feature screenshots (debugger, Database tool, HTTP Client) still to come |
| Public repo on GitHub/GitLab/Bitbucket with all source, assets and run instructions | This repo; run steps in README | VERIFIED on 2026-12-12: the repository page shows Public with the AGPL-3.0 licence in the About box (human's screenshot); a fresh `git clone` of the public URL worked without signing in. It must stay public until judging ends on 3 Feb 2027 |
| Open-source licence file at root, detectable in About | `LICENSE` (full AGPL-3.0 text) | VERIFIED in the file: on 2026-12-11 the human copied the canonical text from gnu.org over it and git showed no change, so it is identical (661 lines each). Still to check by the human once the repo is public: the GitHub About box shows AGPL-3.0 |
| `.idea`, `.junie`, `.air` committed as evidence (encouraged) | `.idea/` and `.junie/guidelines.md` tracked, secrets scanned by `scripts/check_evidence.py`; no `.air/` folder exists | PARTIAL |
| Text description naming JetBrains tools and what each did | README and AI_SHOWCASE | Written in the repo; the Devpost text is still to be entered |
| Methodology write-up | [docs/METHODOLOGY.md](docs/METHODOLOGY.md) | Written; Validation and Limits filled from real results (see AUDIT.md) |
| Working project accessible to judges, free, no restriction until judging ends (3 Feb 2027) | Runs from repo on fixtures, no key; `./demo.sh` from a clean clone of the public URL answered on 2026-12-12 | PARTIAL: runs; the repo and the video must stay public until 3 Feb 2027 |
| Functions as depicted in video and description | Fresh-clone test recorded in METHODOLOGY and log row 33 | VERIFIED for the offline demo on one Mac (Python 3.14, Node 24); older versions untested. The video is rendered from the same demo, not a screen recording |
| Demo video under 3 min, public on YouTube, no copyrighted music or third-party trademarks | Video link in README.md and JUDGES.md | Uploaded as Unlisted (https://youtu.be/yizaOT_wA8A), 2:39. To be set Public before submitting. The narration is computer-generated and the video was rendered in a cloud copy of the app, not recorded on the Mac |
| Third-party data and APIs: rights to use | GRID data per its terms (not redistributed); LLM API per its terms | PENDING (read GRID terms, record in `data/README.md`) |
| Riot policies: original assets only | Original minimal vector radar and icons; disclaimer in README | PLANNED |
| New or significantly updated project after 17 Nov 2026 | Built from scratch in this repo; first commit dated Dec 2026 | VERIFIED by git history |
| No financial or preferential support from Sponsor/Administrator/Promotion Entities | Entrant to confirm and state here | PENDING (entrant statement) |
| English materials | all docs in English | PLANNED |
| Bonus: link to `AI_SHOWCASE.md` | `AI_SHOWCASE.md` in the repo | Written; the direct GitHub URL goes into the Devpost form once the repo is public |
| Entrant eligibility (age of majority, not a promotion entity or judge-affiliated, eligible country) | Entrant to confirm | PENDING (entrant statement) |
