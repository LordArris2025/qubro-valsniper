"""World coordinates to a normalised 0..1 minimap square (docs/SPATIAL.md).

Per map, an affine transform ``u = scale_x * x + offset_x`` and ``v = scale_y * y + offset_y``
built from the bounds GRID declares in ``game-started-round`` (constant per map in all 2,081 real
games). ``v`` grows with world y; the UI flips it for screen coordinates. The unit square
stretches the real map; ``aspect`` is the real width / height so a drawing can restore it.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

# Maps whose declared bounds do not contain the observed positions (see docs/SPATIAL.md).
UNRELIABLE_MAPS = frozenset({"summit"})
# Positions further outside the bounds than this fraction of the map size are off-map sentinels.
MARGIN = 0.10


@dataclass(frozen=True)
class MapBounds:
    """Declared world bounds of one map and the affine transform derived from them."""

    map: str
    min_x: float
    min_y: float
    max_x: float
    max_y: float

    @property
    def scale_x(self) -> float:
        """Unit-square scale along x."""
        return 1.0 / (self.max_x - self.min_x)

    @property
    def scale_y(self) -> float:
        """Unit-square scale along y."""
        return 1.0 / (self.max_y - self.min_y)

    @property
    def offset_x(self) -> float:
        """Unit-square offset along x."""
        return -self.min_x * self.scale_x

    @property
    def offset_y(self) -> float:
        """Unit-square offset along y."""
        return -self.min_y * self.scale_y

    @property
    def aspect(self) -> float:
        """Real map width divided by height."""
        return (self.max_x - self.min_x) / (self.max_y - self.min_y)

    @property
    def reliable(self) -> bool:
        """False for maps whose declared bounds are known to be wrong."""
        return self.map not in UNRELIABLE_MAPS

    def to_unit(self, x: float, y: float) -> tuple[float, float] | None:
        """Map a world point to (u, v) in [0, 1], or None if it is an off-map position.

        Points up to MARGIN outside the bounds are clamped to the edge; anything further (the
        +-50,000 sentinels, about 0.2% of positions) and any point on an unreliable map gives None.
        """
        if not self.reliable:
            return None
        u = self.scale_x * x + self.offset_x
        v = self.scale_y * y + self.offset_y
        if not (-MARGIN <= u <= 1 + MARGIN and -MARGIN <= v <= 1 + MARGIN):
            return None
        return min(max(u, 0.0), 1.0), min(max(v, 0.0), 1.0)


def load_bounds(con: Any) -> dict[str, MapBounds]:
    """Read the declared bounds per map from the ``games`` table (valid games only)."""
    rows = con.execute(
        "SELECT map, min(min_x), min(min_y), max(max_x), max(max_y) FROM games "
        "WHERE valid AND map IS NOT NULL GROUP BY map"
    ).fetchall()
    return {m: MapBounds(m, a, b, c, d) for m, a, b, c, d in rows}
