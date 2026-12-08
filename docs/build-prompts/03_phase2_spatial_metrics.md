# Phase 2: spatial transform and the five metrics

Part A (architect-level): derive the coordinate transform and the clustering parameters. Part B (builder): implement and test.

```
Part A. Context: docs/DATA_REPORT.md, docs/METRICS.md.
Derive, per map, the affine transform (scale_x, scale_y, offset_x, offset_y) from world coordinates to normalised 0..1 minimap space, using the coordinate extents found in the data. Our minimap is an original minimal vector outline, so the target is a normalised square, not a Riot image. Write the derivation and checks to docs/SPATIAL.md. Then choose DBSCAN eps/min_samples (or grid-bin size) by experiment and record the evidence (cluster counts, share in top 3) in docs/SPATIAL.md.

Part B. Implement backend/src/valsniper/spatial/ (transform.py, clustering.py) and backend/src/valsniper/metrics/ (opr.py, opi.py, anchor.py, udv.py, repeek.py) exactly as defined in docs/METRICS.md. Each metric function takes the DuckDB connection (or a DataFrame) plus player_id, map_name, side, and returns a dataclass with value, n, confidence and evidence round IDs.

Tests: for each metric, a tiny synthetic scenario with the expected value computed by hand in a comment. Include edge cases: zero eligible rounds, n < 8, ties.

Acceptance: pytest green; a script prints all five metrics for three real players on at least two maps; numbers spot-checked against 3 rounds by hand (document in docs/evidence/EVIDENCE_LOG.md). Commit with a tool tag.
```

PyCharm part for evidence: step through one metric with the debugger on a real round (screenshot the variables view); use the scientific/data viewer on the cluster arrays.
