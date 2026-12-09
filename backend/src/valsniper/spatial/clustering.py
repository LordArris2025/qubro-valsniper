"""Grid-bin clustering for Anchor Concentration (METRICS.md section 3, docs/SPATIAL.md).

Fixed-grid bins instead of DBSCAN (the fallback METRICS.md names). ANCHOR_GRID (12 x 12) is the
size with the best split-half stability in the Phase 2 experiment; DISPLAY_GRID is for drawing.
"""

from __future__ import annotations

import random
from collections import Counter
from collections.abc import Sequence

ANCHOR_GRID = 12
DISPLAY_GRID = 32

Point = tuple[float, float]
Bin = tuple[int, int]


def bin_index(u: float, v: float, n: int) -> Bin:
    """Bin of a unit-square point on an ``n`` x ``n`` grid; 1.0 falls in the last bin."""
    return min(int(u * n), n - 1), min(int(v * n), n - 1)


def bin_counts(points: Sequence[Point], n: int) -> Counter[Bin]:
    """Number of points per occupied bin."""
    return Counter(bin_index(u, v, n) for u, v in points)


def top_bins(points: Sequence[Point], n: int, k: int = 3) -> list[tuple[Bin, int]]:
    """The k fullest bins, ties broken by bin index so the result is deterministic."""
    counts = bin_counts(points, n)
    return sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))[:k]


def top_k_share(points: Sequence[Point], n: int, k: int = 3) -> float | None:
    """Share of points inside the k fullest bins (the AC value), None without points."""
    if not points:
        return None
    return sum(c for _, c in top_bins(points, n, k)) / len(points)


def baseline_top_k_share(
    pool: Sequence[Point], size: int, n: int, k: int = 3, draws: int = 200, seed: int = 0
) -> float | None:
    """Expected top-k share of ``size`` points drawn at random from ``pool`` (the map norm).

    Sniper positions are largely set by the map, so AC is reported next to this baseline.
    """
    if not pool or size <= 0:
        return None
    rng = random.Random(seed)
    total = 0.0
    for _ in range(draws):
        sample = [pool[rng.randrange(len(pool))] for _ in range(size)]
        total += top_k_share(sample, n, k) or 0.0
    return total / draws
