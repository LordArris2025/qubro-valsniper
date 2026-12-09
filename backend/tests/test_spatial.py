"""Spatial transform and grid-bin tests with hand-computed expectations."""

import pytest
from valsniper.spatial.clustering import (
    ANCHOR_GRID,
    baseline_top_k_share,
    bin_index,
    top_bins,
    top_k_share,
)
from valsniper.spatial.transform import MapBounds

# Split's declared bounds (docs/SPATIAL.md): x -3450..8300 (width 11750), y -10050..950 (11000).
SPLIT = MapBounds("split", -3450.0, -10050.0, 8300.0, 950.0)


def test_transform_corners_and_centre() -> None:
    assert SPLIT.to_unit(-3450.0, -10050.0) == (0.0, 0.0)
    assert SPLIT.to_unit(8300.0, 950.0) == (1.0, 1.0)
    # centre: x = -3450 + 11750/2 = 2425, y = -10050 + 11000/2 = -4550
    u, v = SPLIT.to_unit(2425.0, -4550.0)  # type: ignore[misc]
    assert (u, v) == (pytest.approx(0.5), pytest.approx(0.5))
    assert SPLIT.aspect == pytest.approx(11750 / 11000)  # 1.0682


def test_transform_affine_coefficients() -> None:
    assert SPLIT.scale_x == pytest.approx(1 / 11750)
    assert SPLIT.offset_x == pytest.approx(3450 / 11750)  # 0.29362


def test_margin_clamps_and_sentinels_are_dropped() -> None:
    # 5% past the right edge (8300 + 587.5) clamps to 1.0; 10% rule keeps it.
    assert SPLIT.to_unit(8300.0 + 587.5, -4550.0) == (1.0, pytest.approx(0.5))
    # the +-50,000 off-map sentinel is dropped
    assert SPLIT.to_unit(-50000.0, -767.0) is None
    assert SPLIT.to_unit(50000.0, -767.0) is None


def test_unreliable_map_gives_none() -> None:
    summit = MapBounds("summit", 300.0, -50.0, 12700.0, 10250.0)
    assert summit.reliable is False and summit.to_unit(5000.0, 5000.0) is None


def test_bin_index_edges() -> None:
    assert bin_index(0.0, 0.0, 12) == (0, 0)
    assert bin_index(1.0, 1.0, 12) == (11, 11)  # 1.0 must not fall off the grid
    assert bin_index(0.5, 0.999, 12) == (6, 11)  # 0.5 * 12 = 6.0 -> bin 6
    assert ANCHOR_GRID == 12


def test_top_k_share_hand_value() -> None:
    # 10 points: 4 in bin (0,0), 3 in (6,6), 2 in (11,11), 1 in (3,8) -> (4 + 3 + 2) / 10
    pts = [(0.05, 0.05)] * 4 + [(0.5, 0.5)] * 3 + [(0.95, 0.95)] * 2 + [(0.3, 0.7)]
    assert top_k_share(pts, 12) == pytest.approx(0.9)
    assert top_bins(pts, 12) == [((0, 0), 4), ((6, 6), 3), ((11, 11), 2)]


def test_ties_are_broken_by_bin_index_and_edge_cases() -> None:
    pts = [(0.05, 0.05), (0.5, 0.5), (0.95, 0.95), (0.3, 0.7)]  # four bins, one point each
    assert [b for b, _ in top_bins(pts, 12)] == [(0, 0), (3, 8), (6, 6)]
    assert top_k_share(pts, 12) == pytest.approx(0.75)  # 3 of 4
    assert top_k_share([], 12) is None
    assert top_k_share([(0.1, 0.1)], 12) == 1.0  # a single point is fully concentrated


def test_baseline_trivial_cases_and_reproducibility() -> None:
    same = [(0.2, 0.2)] * 5
    assert baseline_top_k_share(same, size=7, n=12) == pytest.approx(1.0)
    # three points always fit in the top 3 bins
    spread = [(i / 12 + 0.01, 0.5) for i in range(12)]
    assert baseline_top_k_share(spread, size=3, n=12) == pytest.approx(1.0)
    a = baseline_top_k_share(spread, size=20, n=12, seed=1)
    assert a == baseline_top_k_share(spread, size=20, n=12, seed=1)
    assert baseline_top_k_share([], size=5, n=12) is None
