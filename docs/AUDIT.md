# Independent audit (2026-12-09)

**What this is.** After Phase 4 the main agent started a second agent in a fresh context, gave it only a checklist (no conclusions, no summaries), and asked it to verify the repository at commit `6dcbbd1` from the raw data and git history. The auditor worked read-only inside the repo, wrote its scratch files under `/tmp/audit/`, and returned the report below. The same model family wrote the code and ran the audit, so this is an independent *context*, not an independent *team*; a human or a different reviewer would add more. The report is reproduced as received, then each finding is answered with what was checked and what changed.

## Report as received

### 1. Metrics recomputed from the raw files: PASS
Method: the auditor scanned all 857 raw series with its own code (written before it read `metrics/*.py`), using the end-of-buy-phase event as the round boundary, `inventory.items[].id == 'operator'` for holding an Operator, and only games present in `meta/games.csv` with `session_valid` true.
- **OPR:** player 41138 split defender 83/164 = 0.5061; player 39848 haven defender 51/133 = 0.3835; player 17022 abyss attacker 20/79 = 0.2532. The app gave identical values (difference 0). Four more player/map cases also matched.
- **OPI (25 s window):** 41138 split defender 19 kills, 4 deaths over 23 duels = +0.6522; 39848 haven defender 5, 8 over 13 = -0.2308; 17022 abyss attacker 4, 1 over 5 = +0.6. All matched.
- **RPA (damage form):** 14/49, 5/15, 0/8. All matched.
- **One discrepancy, explained:** for player 12780 on lotus defender the auditor first got OPI 0.4545 against the app's 0.6364. A kill and the same player's death carry the same timestamp in series 2938733 game 2 round 10; the auditor's tie-break was arbitrary, the app's stream-order "first kill" is right, and after correcting its tie-break the numbers agreed.
- Anchor Concentration and UDV were not recomputed (the checklist asked for three metrics). Database totals confirmed: 857 series, 2,168 games, 1,983 valid.

### 2. Grounding validator: PARTIAL
All seven required bad briefs were rejected or forced as documented (made-up round, invented hotspot, number not in the input, an Anchor value next to "accuracy", wrong timing window, low confidence without caveat; a contradicting confidence level is forced, not rejected). Cases that **passed but should not**: a number written as words ("seventy-three percent"); a percentage that equals any count or n (for example OPR 35% in "pick rate is 35%" passes because 35 is also an n); keywords shared between metrics ("duel" for OPI and RPA, "second" for RPA and timing); small integers 1 to 3 always free; an empty `cited_rounds`; citations not tied to claims; `timing_window_sec = None` accepted; an input payload whose stored confidence contradicts its n; qualitative or injected text without digits.

### 3. Licence, secrets, data, assets: PASS with minor notes
- LICENSE is the AGPL-3.0 text but reflowed (indentation and line breaks removed) and with `http://` instead of `https://` in 3 URLs; 5,535 words otherwise identical.
- 31 commits searched over all revisions: no keys or tokens, no `.zst`, `.jsonl`, `.parquet` or `.duckdb` ever committed, no raw event blocks, no player nicknames (655-name dictionary, 0 hits), no Riot assets in the screenshots viewed.
- `fixtures/llm_cache/demo.sqlite`: 18 profiles, 4 footprints, 18 briefs; player names null; contains real team names, real `series_id` / game number / round number values and numeric player ids; no raw coordinates, game UUIDs or event ids.
- `.gitignore` ignores `data/grid/`, `*.duckdb`, `.env*` and `node_modules/`.

### 4. Evidence log and documentation claims: PARTIAL
`scripts/check_evidence.py`: no failures, six warnings (no `.air/` folder, only 4 screenshots, and TO COMPLETE markers in AI_SHOWCASE, METHODOLOGY, README and JUDGES). All 31 commit subjects carry an allowed tag. One commit is tagged `[JB:PyCharm]` (2038a04) with no matching log row; none is tagged `[JB:Junie]`. Test counts in the log were off by one in several rows (row 4 says 21, actual 22; row 5 says 22 new, actual 20; rows 6 and 7 together say 33 LLM tests, actual 34). The README line "5 real Muse Spark calls passed" cannot be verified by the auditor and the committed cache holds 0 AI-written briefs (disclosed in the README). README line 6 still said "build in progress". No document claimed Junie, the debugger, the HTTP Client or the Database tool as used.

### 5. Fresh-clone test: PASS
Clone of committed state into an empty folder: `make setup` 36 s, `make test` 21 s (86 pytest, ruff clean, 2 vitest, build, 2 Playwright), `make demo` served `/api/status` (mode fixtures, 3 players), `/api/players`, `/api/dossier` and the UI with no key, database or network. Tested on Python 3.14.7 and Node 24 only. Default port 8000 may clash with a judge's own server.

### 6. Top risks (auditor's ranking)
1. No demo video and no hosted demo; several documents still marked pending.
2. Thin JetBrains-tool evidence (Junie unused, no `.air`, 4 screenshots, no debugger, Database tool or HTTP Client shown, one `[JB:PyCharm]` commit without a log row).
3. The demo contains no AI-written text: all 18 committed briefs are template text.
4. Weak analytical signal (Anchor Concentration about 4 points above the map baseline), estimated metrics, 3 demo players, no coach review.
5. Licence and data hygiene details (reflowed LICENSE, real series ids and team names in the fixture, test-count errors in the log).

### Findings table (auditor)
High: pending docs and video; thin tool evidence. Medium: validator gaps (three rows); demo fixture all template and exposing real ids. Low: LICENSE reflow; log test counts; `http/http-client.env.json` "tracked although ignored"; default port and Python 3.12 only claimed.

## Disposition (what the main agent checked and changed)
| Finding | Checked | Action |
|---|---|---|
| Metrics match | Accepted; the tie-break note confirms the stream-order rule | None. Anchor and UDV remained unrecomputed by the audit. **Update 2026-12-10:** recomputed from the database tables by a separate script, 18 of 18 demo profiles matched (METHODOLOGY.md, evidence row 29); not yet from the raw files. |
| Validator: percentage equal to a count | Reproduced as a gap | **Fixed**: a `%` value must equal a metric value, never a count. Test added. |
| Validator: number words | Reproduced | **Fixed**: spelled-out numbers above three and the word "percent" are rejected (the template wording "nine in ten" was changed to "most"). Test added. |
| Validator: shared keywords | Reproduced | **Fixed**: every keyword belongs to one metric. Test added. |
| Validator: empty citations | Reproduced | **Fixed**: a brief must cite evidence when the input has some. Test added. |
| Validator: inconsistent input confidence | Reproduced | **Fixed**: the payload's confidence is recomputed from n and a mismatch is rejected. Test added. |
| Validator: tightened rule caught the fixture | One of the 18 committed briefs failed the stricter validator (the "nine in ten" sentence) | Fixture regenerated; all 18 pass (test `test_every_fixture_brief_passes_the_validator`). |
| Validator: small integers 1 to 3, citations not tied to claims, free text, `timing_window_sec = None` | Confirmed as limits | **Not fixed, documented** in METHODOLOGY: the validator guarantees that numbers and cited rounds exist and sit in the right context, not that every sentence is true. |
| LICENSE reflowed, `http://` URLs | Confirmed by the auditor | **Not changed by the agent** (project rule: do not edit LICENSE). Human to replace it with the canonical text (see the hand-off note). |
| `http/http-client.env.json` "listed in .gitignore" | **Not true**: `.gitignore` lists only `http-client.private.env.json`, the file that holds a key | None. The public files hold only a base URL and are meant to be tracked. |
| Test counts in the log | Confirmed by `pytest --collect-only` | **Corrected** in `EVIDENCE_LOG.md` (rows 4, 5, 7), marked as corrected after the audit. |
| `[JB:PyCharm]` commit without a log row | Confirmed | Row added (the human's `git add .idea` commit from the PyCharm terminal). |
| README line 6 "build in progress" | Confirmed | Updated. |
| Demo has no AI text | Confirmed, and disclosed | Was open at the audit. **Update 2026-12-10:** the fixture was regenerated with a key; 10 of 18 briefs are AI-written and 8 are template text (evidence rows 22 to 26). |
| Real series ids and team names in the fixture | Confirmed; aggregates only, a human decision (option A, 2026-12-09) | **Open for the human**: acceptable under the licence reading made on 2026-12-09, to be re-read before submission. |
| Port 8000 clash; only Python 3.14 tested | Confirmed | `./demo.sh` picks a free port; README now states what was tested. |
| Thin tool evidence, no video, no coach review | Confirmed | **Open** (human tasks). Update after the audit: one Junie session was run and logged (evidence log row 15); the debugger, Database tool and HTTP Client screenshots are still missing. |
