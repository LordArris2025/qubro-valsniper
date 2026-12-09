# Methodology

Short write-up for the hackathon submission. Every number in this file comes from a run recorded in `docs/evidence/EVIDENCE_LOG.md` or from the independent audit in `docs/AUDIT.md`.

## Problem
Pre-match preparation for a VALORANT or Game Changers coaching staff includes working out how an opposing Operator player behaves: where they hold, how often they take the rifle, how they fare in opening duels and what disrupts them. Today this is manual VOD review.

## Approach
1. **Measure first.** Official GRID series are parsed into round-level tables. Five metrics (see [METRICS.md](METRICS.md)) are computed in SQL and Python, with sample size and confidence on every number.
2. **Explain second.** A language model gets only the aggregates and a list of evidence round IDs. It must answer in a fixed JSON schema and may cite only IDs it was given; a validator rejects anything else.
3. **Show the evidence.** Every claim in the briefing links back to rounds a coach can open.
4. **Stay honest about uncertainty.** Low-n profiles are labelled, not hidden.

## Why this addresses the category
The Operator Tendency & Sniper Profiler blueprint asks for a tool that profiles sniper behaviour for scouting. This project narrows to the Operator and goes deep: five defined metrics, spatial anchors on a minimap, and counter-play suggestions tied to evidence.

## Validation
- **Data first.** A 20-series sample was inspected before any metric was written; the answers are in [DATA_VALIDATION.md](DATA_VALIDATION.md) and [DATA_REPORT.md](DATA_REPORT.md). The full ingest of all 857 series loaded with 0 bad lines (298,700 kills, 1,145,430 damage events, 42,859 rounds).
- **Hand-checked rounds.** Three real rounds (two series) were compared with the raw event stream by the author: time of the first kill, killer, victim and weapon all matched, including one round outside the 25 s window that is correctly excluded.
- **Independent recomputation.** A second agent in a fresh context recomputed OPR, OPI and RPA from the raw files with its own code for three players on three map and side combinations, plus four more cases for OPR and OPI. Every value matched the app. One apparent mismatch was the auditor's own tie-break for two events with the same timestamp (the app's stream order was correct). Anchor Concentration and UDV were not independently recomputed. See [AUDIT.md](AUDIT.md).
- **Tests.** 91 backend tests, each metric with a hand-computed expected value; 24 UI unit tests; 5 browser tests (judge path in under a minute on the offline demo; layout at three window sizes).
- **Grounding.** The validator rejects a cited round, a hotspot, a timing window or a number that is not in the input, a percentage that is not a metric value, a number placed in a sentence that does not name its metric, spelled-out numbers, an empty citation list, and an input whose confidence contradicts its sample size. Real model calls: 5 live calls on 2 cached dossiers, after three prompt iterations, passed; the failures along the way (a truncated answer, an unrounded answer, a metric called "accuracy") are in the evidence log.
- **Fresh clone.** The committed state was cloned into an empty folder twice (by the author and by the auditor): `make setup`, `make test` and `make demo` worked with no key, no database and no network. Tested on Python 3.14.7 and Node 24 only.

## Limits
- **Data.** GRID has no shot events, no blind event and no landing positions for utility; main-feed positions are event snapshots in x and y only. Because of that: Re-Peek uses damage events, UDV is a cast-based estimate (an enemy flash or smoke cast within 3 s before the death and aimed within 30 degrees), and OPR eligibility ("could afford an Operator") is an estimate. Operator pick-ups are not events, so the origin of an Operator (carried over, bought, picked up) is inferred.
- **Skipped and excluded.** 15,712 retraction events (`!` types) are skipped, so a retracted event may remain in the tables; stub games and games in an invalid session are excluded through `meta/games.csv`; 497 cases of a victim killed twice in one round (0.17% of kills) are unexplained beyond Sage revives; the map `summit` has wrong declared bounds and is unsupported.
- **Statistics.** Anchor Concentration is only about 4 points above what random Operator positions on the same map give, and the ranking between players is weak ([SPATIAL.md](SPATIAL.md)); it is therefore always shown with its map norm. Most players have a Low or Medium sample.
- **The AI layer.** The validator guarantees that numbers and cited rounds exist and sit in the right context. It does not check that every qualitative sentence is true, that a cited round supports the claim, or that small integers (1 to 3) are right. The committed demo briefs are deterministic template text; the live model was exercised in development but is not shown in the offline demo.
- **Validation gaps.** No coach has reviewed the metrics or the interface. The three demo players are not a random sample.

## How it was built
Inside PyCharm with JetBrains Air (Claude agent) and, for one task (UI unit tests), Junie. See [../AI_SHOWCASE.md](../AI_SHOWCASE.md) and [evidence/](evidence/README.md).
