# Devpost text (draft; every claim below is backed in the repo)

**Category:** Category 1 (VAL/GC), Operator Tendency & Sniper Profiler. **Bonus:** Best AI-Powered Workflow Story, see `AI_SHOWCASE.md`.

## Tagline
Pre-match Operator dossiers from GRID data: five measured metrics, a minimap, evidence rounds, and a counter-play brief that can only cite what it was given.

## The problem
Before a match, a coaching staff learns how an opposing Operator player behaves by hours of video review: where they hold, when they take the rifle, how they fare in the first duel, what disrupts them.

## What it does
Pick an Operator player, a map and a side. In under a minute you get:
- **Five defined metrics** (Op Presence, Opening Pick, Anchor Spots, Utility Link, Re-Peek), each with its sample size and a High/Medium/Low confidence label; two are labelled estimates because GRID has no purchase or blind events.
- **A minimap** drawn from data, not game art: the outline is the density of fights on that map, with the player's Operator kills and deaths as heat, the three busiest cells as numbered rings, and every evidence round selectable.
- **Evidence rounds** behind each claim, with a round timeline.
- **A counter-play brief** whose numbers come from code and whose text may cite only the rounds in its input; a validator rejects invented rounds, numbers and mislabelled metrics. The brief shows whether it is template text or AI-written.
- **A printable one-page briefing.**
It runs from a fresh clone with one command (`./demo.sh`): no API key, no GRID download, no network.

## How we built it
- **Data:** all 857 official GRID series were parsed in a streaming loader into DuckDB (0 bad lines; 298,700 kills, 1,145,430 damage events, 42,859 rounds). The real schema was discovered first: GRID has no shot events and no blind events, so Re-Peek uses damage events and the utility metric is a cast-based estimate, both stated in the app.
- **Metrics:** Python and SQL with a hand-computed unit test per metric. A second agent recomputed OPR, OPI and RPA for several players from the raw files with its own code and matched the app; Anchor Concentration and UDV were recomputed for all 18 demo profiles from the database tables by a separate script and matched.
- **AI layer:** the model receives aggregates and evidence round ids only, answers in a fixed JSON schema, and a validator checks the answer. Provider chain: cache, live Muse Spark, deterministic template, so the app works with no key. The demo fixture was generated once with a key: 10 of 18 briefs are AI-written and passed the validator, 8 fell back to template.
- **Interface:** React, Vite and TypeScript with a Canvas minimap; FastAPI backend.
- **JetBrains tools:** the project was developed in PyCharm; the coding agent ran inside JetBrains Air and PyCharm's Agents panel (Claude through JetBrains AI), with diffs reviewed by a human before each push. Every commit is tagged by the tool that wrote it, every working step is logged in `docs/evidence/EVIDENCE_LOG.md`, and `.idea/` and `.junie/guidelines.md` are committed. Junie (Chat in PyCharm, in a separate git worktree) wrote the UI unit tests for the Canvas drawing and formatting helpers in one short session: 22 new tests, committed by a human as `[JB:Junie]` and re-checked by the other agent (log row 15). Four more Junie tasks are prepared and were not run.

## Challenges and what we learned
- The data did not contain what the proposal assumed (no shots, no blind events), so the metrics were redefined from the real fields before any code was written.
- A first statistic looked convincing and was an artefact of sample size; measured against a random baseline, Anchor Concentration is only a few points above the map norm, so the app always shows it with that norm.
- A live model labelled a real number with the wrong metric ("46% accuracy"); the validator was extended, then hardened again after an independent audit, which also caught a wrong sentence in our own template. Reading every brief of two regenerations found more that the validator had passed (OPI written as a win rate, invented compass directions, "buys the Operator"); each became a rule.
- A real browser window is shorter than the screen: the demo brief was squeezed until a screenshot from the human exposed it.

## Accomplishments
Runs offline from a fresh clone; 99 backend tests, 24 UI unit tests and 5 browser tests; an independent audit recorded in `docs/AUDIT.md`; honest evidence log with the failures included.

## Limits (also in the app and `docs/METHODOLOGY.md`)
Estimated eligibility and utility link; no coach has reviewed it; three demo players; 10 of the 18 demo briefs are written by Muse Spark 1.3 and 8 are template text (the badge says which); the validator checks numbers and citations, not every qualitative sentence.

## What's next
A coach review of the metrics and interface; a validator rule that forces a caveat when a brief rests on a small sample; more players in the fixture file; a hosted demo.

## Links to provide
- Repository: https://github.com/LordArris2025/qubro-valsniper (public, AGPL-3.0)
- Demo video: [YouTube link, after upload]
- Methodology: `docs/METHODOLOGY.md`
- Bonus (AI workflow story): `AI_SHOWCASE.md`
- Built with: Python, DuckDB, FastAPI, React, TypeScript, Vite, Canvas, Pydantic, Muse Spark, PyCharm, JetBrains Air
