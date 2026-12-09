# Tasks for Junie (bounded, non-critical)

**Status (2026-12-09):** T1 done in one Junie session (commit `[JB:Junie]`, evidence log row 15). T2 to T5 not run.

Junie works in its own git worktree and branch, so it never touches the files the main agent is editing. The human reviews and merges. Every commit Junie makes starts with `[JB:Junie]` (the commit-msg hook enforces a tag; use only what is true). A session is logged in `docs/evidence/EVIDENCE_LOG.md` by the human, with what Junie did and what was corrected or rejected.

## Setup (human, once)
```bash
# 1. install the Junie CLI (script read before use: installs to ~/.local/bin, adds one PATH line to ~/.zshrc)
curl -fsSL https://junie.jetbrains.com/install.sh | bash
# 2. open a new terminal, then log in when `junie` starts (JetBrains account) or use a Junie API key
# 3. the worktree (already created if you see ../qubro-valsniper-junie)
cd ../qubro-valsniper-junie && make setup && junie
```
In PyCharm, after step 1 press **Retry** next to Junie's Terminal in the Agents panel; Junie Chat can also be used by opening the worktree folder as a project.

## Rules for every task (paste at the start of the session)
> Read AGENTS.md and .junie/guidelines.md first. Work only in this worktree. Do not edit LICENSE, scripts/hooks/, owner/, fixtures/, docs/evidence/ or anything under data/. Never add GRID data or secrets. Run `.venv/bin/python -m pytest -q`, `.venv/bin/ruff check backend` and, for UI changes, `cd frontend && npm test && npm run build` before each commit. Small commits, each starting with `[JB:Junie]`. If something is unclear or a test fails and you cannot fix it, stop and say so instead of weakening the test. Do not claim anything works unless a command you ran shows it.

## T1. Frontend unit tests
Add vitest tests in `frontend/tests/unit/` for `src/lib/draw.ts` (`cellAt` edges and orientation, `drawScene` with a fake 2D context recording calls) and `src/lib/format.ts`. At least 10 new tests, no behaviour change. Acceptance: `npm test` green, `npm run build` green.

## T2. Accessibility review
Review `frontend/src/components/*` and `src/styles.css` for keyboard use, aria labels, focus order and colour contrast (compute contrast ratios for text on its background from the CSS variables). Write findings to `docs/junie/A11Y_REVIEW.md` (table: issue, where, severity, fix). Then fix at most 5 low-risk issues in separate commits. Acceptance: `cd frontend && npm run build && npx playwright test` still passes.

## T3. Ingestion edge-case tests
In `backend/tests/` add tests for `valsniper.ingest.extract` using only the synthetic builders (`valsniper.synthetic`): a retraction event (a type containing `!`) is skipped and counted in `skipped`; a second `grid-started-feed` starts session 2; a kill before any round is skipped and counted; a damage event with two weapon sources gives `weapon = None`. If a test reveals a bug, do not fix the source: report it in the commit message and in `docs/junie/FINDINGS.md`.

## T4. Static typing pass
Add `mypy` to the `dev` extra in `pyproject.toml` with a lenient config, run it on `backend/src`, and fix the reported errors with annotations only (no behaviour change). Acceptance: `mypy backend/src` reports no errors and all tests still pass.

## T5. Docs consistency review
Check every command and path written in `README.md`, `docs/*.md` and `JUDGES.md` against the repository (does the file exist, does the make target exist, are numbers like test counts still right). Write a list to `docs/junie/DOC_REVIEW.md` and fix only typos and broken links.

## Not for Junie
Metric definitions, the validator, the LLM prompt, the fixtures and the data licence handling stay with the main agent and the human.
