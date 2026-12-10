"""Anchor Concentration (docs/METRICS.md section 3, docs/SPATIAL.md)."""

from __future__ import annotations

from typing import Any

from valsniper.metrics.common import (
    Evidence,
    MetricResult,
    confidence,
    side_clause,
    unique_evidence,
)
from valsniper.spatial.clustering import (
    ANCHOR_GRID,
    baseline_top_k_share,
    bin_index,
    top_bins,
    top_k_share,
)
from valsniper.spatial.transform import load_bounds

POINTS_SQL = """
SELECT series_id, game_number, round_number, x, y FROM (
  SELECT k.series_id, k.game_number, k.round_number, k.killer_x AS x, k.killer_y AS y,
         k.killer_side AS side, k.killer_id AS pid
  FROM kills k JOIN games g USING (series_id, game_id, session)
  WHERE g.valid AND g.map = ? AND k.weapon = 'operator'
  UNION ALL
  SELECT k.series_id, k.game_number, k.round_number, k.victim_x, k.victim_y, k.victim_side,
         k.victim_id
  FROM kills k JOIN games g USING (series_id, game_id, session)
  JOIN operator_rounds o ON o.series_id = k.series_id AND o.game_id = k.game_id
    AND o.session = k.session AND o.round_number = k.round_number
    AND o.player_id = k.victim_id AND o.held_at_buy_end
  WHERE g.valid AND g.map = ?
) WHERE x IS NOT NULL AND y IS NOT NULL{side}{player}
"""


def anchor_concentration(
    con: Any, player_id: str, map_name: str, side: str | None = None
) -> MetricResult:
    """AC = share of Operator kill and death positions in the 3 fullest 12 x 12 bins.

    Positions: the killer at each Operator kill and the victim at each death while holding an
    Operator (no shot events exist). Reported with the map baseline (the same measure for random
    positions of the same map and size) because Operator spots are largely set by the map.
    """
    bounds = load_bounds(con).get(map_name)
    if bounds is None or not bounds.reliable:
        return MetricResult("AC", None, 0, confidence(0), [], {"reason": "map bounds unavailable"})
    frag, sparams = side_clause(side, "side")
    mine = con.execute(
        POINTS_SQL.format(side=frag, player=" AND pid = ?"),
        [map_name, map_name, *sparams, player_id],
    ).fetchall()
    pool_rows = con.execute(
        POINTS_SQL.format(side=frag, player=""), [map_name, map_name, *sparams]
    ).fetchall()

    kept, ev_rows, kept_ev = [], [], []
    for s, g, r, x, y in mine:
        p = bounds.to_unit(x, y)
        if p is not None:
            kept.append(p)
            ev_rows.append((s, g, r))
            kept_ev.append(Evidence(str(s), int(g), int(r)))
    # sorted: the SQL has no ORDER BY, and the baseline samples by index, so row order leaked in
    pool = sorted(p for *_, x, y in pool_rows if (p := bounds.to_unit(x, y)) is not None)
    n = len(kept)
    value = top_k_share(kept, ANCHOR_GRID)
    baseline = baseline_top_k_share(pool, n, ANCHOR_GRID) if n else None
    return MetricResult(
        "AC",
        value,
        n,
        confidence(n),
        unique_evidence(ev_rows),
        {
            "source": "operator kills and deaths",
            "grid": ANCHOR_GRID,
            "top_cells": top_bins(kept, ANCHOR_GRID),
            "cell_evidence": {
                cell: sorted(
                    {
                        e
                        for p, e in zip(kept, kept_ev, strict=True)
                        if bin_index(*p, ANCHOR_GRID) == cell
                    }
                )
                for cell, _ in top_bins(kept, ANCHOR_GRID)
            },
            "map_baseline": baseline,
            "excess_over_baseline": None if value is None or baseline is None else value - baseline,
            "dropped_off_map": len(mine) - n,
            "pool_size": len(pool),
        },
    )
