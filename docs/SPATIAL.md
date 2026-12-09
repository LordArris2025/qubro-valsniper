# SPATIAL: coordinate transform and grid choice (Phase 2, Part A)

All numbers come from `data/valsniper.duckdb` (857 series, valid games only) and are reproducible with `scripts/spatial_experiments.py` (grid experiment) and the SQL quoted below. No real GRID rows are stored here.

## 1. Transform
GRID declares per game `map.bounds.min/max` (x, y). Findings:
- The bounds are **identical for every game of a map** (1 distinct bounds per map in all 1,983 valid games, 13 map names).
- 99.64% to 99.99% of kill, death and Operator-damage positions lie inside the declared bounds plus a 5% margin on every map except `summit`.
- Main-feed positions have x and y only (no z).

So the transform is the affine map from the declared bounds to the unit square: `u = scale_x * x + offset_x`, `v = scale_y * y + offset_y`, with `scale = 1 / (max - min)` and `offset = -min * scale` (`backend/src/valsniper/spatial/transform.py`). It stretches the real map (aspect ratios between about 0.9 and 1.2), so `aspect = width / height` is exposed for drawing. `v` grows with world y; the UI flips it for screen coordinates. Hand-computed corner, centre and coefficient checks are in `backend/tests/test_spatial.py`.

## 2. Off-map positions and unreliable maps
- About 0.14% of damage positions and 0.2% of kill positions are sentinels near x = +-50,000 (y small), e.g. around -50,000 to -51,200 and +50,700. They are dropped: anything more than 10% of the map size outside the bounds returns `None`, and up to 10% outside is clamped to the edge.
- `summit` (3 valid games, 454 sampled kills) has declared bounds x 300..12700, y -50..10250, but observed kill positions run x 3,727..10,639 and y 150..12,191: only 82.4% fall inside bounds + 5%. The bounds are wrong for that map, so `summit` is marked unreliable (`UNRELIABLE_MAPS`) and yields no coordinates. It has far too little data for a profile anyway.

## 3. Grid size for Anchor Concentration
Points: Operator kill positions (killer) and Operator deaths (victim who held an Operator at the end of the buy phase) in valid games, 15,194 points, 2,184 (player, map, side) groups, 283 with n >= 15, 612 with n >= 8.

Raw top-3 share by grid size (n >= 15 groups):

| grid | median AC | IQR | split-half rank correlation |
|---|---|---|---|
| 8 x 8 | 0.412 | 0.360-0.471 | 0.199 |
| 12 x 12 | 0.333 | 0.289-0.400 | 0.377 |
| 16 x 16 | 0.294 | 0.250-0.342 | 0.388 |
| 24 x 24 | 0.250 | 0.200-0.300 | 0.567 |
| 32 x 32 | 0.227 | 0.187-0.267 | 0.642 |
| 48 x 48 | 0.192 | 0.161-0.241 | 0.724 |
| 64 x 64 | 0.182 | 0.146-0.218 | 0.802 |

The raw correlation rises with grid size, but that is an artefact: a fine grid makes AC about 3 / n, so it mostly reflects the number of points. Controlling for that (AC minus the AC of random points drawn from the same map's pooled Operator positions, same n, 20 draws):

| grid | median excess over map baseline | players above baseline | split-half rank correlation of the excess |
|---|---|---|---|
| 8 x 8 | +0.045 | 73% | 0.081 |
| 12 x 12 | +0.038 | 76% | 0.186 |
| 16 x 16 | +0.039 | 78% | 0.082 |
| 24 x 24 | +0.037 | 76% | 0.050 |
| 32 x 32 | +0.034 | 73% | 0.066 |
| 48 x 48 | +0.027 | 70% | -0.084 |
| 64 x 64 | +0.020 | 65% | 0.034 |

By sample size, 12 x 12: n 15-24 rho = +0.257 (162 groups), n 25-39 rho = -0.004 (91 groups), n >= 40 rho = +0.284 (30 groups).

## 4. Decisions and honest reading
- **Grid bins, not DBSCAN** (the fallback METRICS.md allows; human agreed, 2026-12-09). No extra dependency, easy to explain.
- **Anchor grid 12 x 12** (`ANCHOR_GRID`), about 10 m per cell on a 100 m map: the best controlled stability. **Display grid 32 x 32** (`DISPLAY_GRID`) for the minimap only.
- **What the data says about the metric:** a player's Operator positions are only about 4 percentage points more concentrated than random Operator positions on the same map, and the player-to-player ranking of that excess is close to noise between two halves of the data (rho 0.05 to 0.28). Snipers mostly use the map's standard angles. Therefore Anchor Concentration must be shown **with its map baseline and sample size**, never as a bare "static / mobile" label, and the confidence rules in METRICS.md apply. The baseline function is `baseline_top_k_share`.
- Only 30 groups have n >= 40, so even the 12 x 12 estimate is rough. Re-run `scripts/spatial_experiments.py` if more data or Operator damage positions are added.

## 5. Reproduce
`python scripts/spatial_experiments.py` (needs the ingested database). The experiment draws random baselines with a fixed seed (7).
