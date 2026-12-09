# Methodology

Short write-up for the hackathon submission. Parts marked TO COMPLETE are filled in with real results during the build; nothing here is a claim until completed.

## Problem
Pre-match preparation for a VALORANT or Game Changers coaching staff includes working out how an opposing Operator player behaves: where they hold, how often they take the rifle, how they fare in opening duels and what disrupts them. Today this is manual VOD review.

## Approach
1. **Measure first.** Official GRID series are parsed into round-level tables. Five metrics (see [METRICS.md](METRICS.md)) are computed in SQL and NumPy, with sample size and confidence on every number.
2. **Explain second.** A language model gets only the aggregates and a list of evidence round IDs. It must answer in a fixed JSON schema and may cite only IDs it was given; a validator rejects anything else.
3. **Show the evidence.** Every claim in the briefing links back to rounds a coach can open.
4. **Stay honest about uncertainty.** Low-n profiles are labelled, not hidden.

## Why this addresses the category
The Operator Tendency & Sniper Profiler blueprint asks for a tool that profiles sniper behaviour for scouting. This project narrows to the Operator and goes deep: five defined metrics, spatial anchors on a minimap, and counter-play suggestions tied to evidence.

## Validation (TO COMPLETE)
- Hand-checked rounds: ____ rounds across ____ series compared to event streams. Result: ____
- Metric unit tests: ____ passing.
- Cache replay and offline run: ____ (fresh-clone test date: ____)

## Limits (TO COMPLETE)
Dataset coverage, events that were not available (see DATA_REPORT.md), small samples for some players.

## How it was built
Inside PyCharm with JetBrains Air (Claude agent). Junie has not been used so far. See [../AI_SHOWCASE.md](../AI_SHOWCASE.md) and [evidence/](evidence/README.md).
