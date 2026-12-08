# Phase 0: data discovery (architect-level)

```
Context: read .junie/guidelines.md, docs/BLUEPRINT.md, docs/METRICS.md and docs/DATA_VALIDATION.md.
The real GRID VALORANT files are in data/grid/ (git-ignored): val/*.jsonl.zst, val-ability-supplements/*.jsonl.zst, meta/.

Task: write scripts/inspect_grid.py (stdlib + zstandard + orjson) that, for a sample of up to 20 series, prints:
1. the structure of a few raw lines (keys, nesting, types), without printing huge payloads;
2. a count of every event type and, for each type, the presence rate of every field;
3. which events carry positions, timestamps, weapon names/IDs, player IDs, round numbers;
4. whether weapon-fire, flash, smoke, blind, credit and purchase information exists, and where;
5. the coordinate min/max per map.
Output a Markdown report to docs/DATA_REPORT.md with real numbers.

Do not assume field names. Discover them. If something in docs/METRICS.md depends on a field that does not exist, list it under "Metric impact" with the fallback already written in METRICS.md.

Then fill the Answer column of docs/DATA_VALIDATION.md from the report.

Acceptance: running `python scripts/inspect_grid.py --data data/grid --sample 20` finishes and writes docs/DATA_REPORT.md; rows 1 to 9 of DATA_VALIDATION.md are answered with counts. Commit with tag [JB:Air] or [JB:Junie].
```

PyCharm part for evidence: run the script, open one raw line in the Python console or debugger, screenshot it.
